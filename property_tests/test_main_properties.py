"""Property-based tests for ``src.main``.

Kept separate from ``tests/`` (unit) and ``acceptance/`` (Gherkin-driven) so
they run as their own explicit verification step:

    uv run pytest property_tests/ -q
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from hypothesis import given, strategies as st

import src.main as main

# Video IDs are opaque alphanumeric tokens (YouTube-style); this keeps
# generated examples realistic and side-steps whitespace/newline edge cases
# that are irrelevant to the properties under test.
video_id_strategy = st.from_regex(r"[A-Za-z0-9_-]{1,20}", fullmatch=True)
entry_strategy = st.one_of(st.none(), st.fixed_dictionaries({"id": video_id_strategy}))


@given(video_ids=st.lists(video_id_strategy, max_size=20))
def test_history_round_trip(video_ids):
    """Every id saved via save_to_history is present in load_history,
    regardless of order, duplicates, or how many ids were saved (round trip)."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        history_file = str(Path(tmp_dir) / "history.txt")
        with patch.object(main, "HISTORY_FILE", history_file):
            for video_id in video_ids:
                main.save_to_history(video_id)

            assert main.load_history() == set(video_ids)


@given(entries=st.lists(entry_strategy, max_size=20))
def test_list_playlist_video_ids_preserves_order_and_skips_none(entries):
    """Returned ids are exactly the non-None entries' ids, in original order
    (parsing stability): falsy/None entries never appear, nothing is reordered
    or invented."""
    mock_instance = MagicMock()
    mock_instance.extract_info.return_value = {"entries": entries}
    mock_class = MagicMock()
    mock_class.return_value.__enter__ = MagicMock(return_value=mock_instance)
    mock_class.return_value.__exit__ = MagicMock(return_value=False)

    with patch("src.main.yt_dlp.YoutubeDL", mock_class):
        result = main.list_playlist_video_ids("PL_any")

    assert result == [entry["id"] for entry in entries if entry is not None]


@given(
    known_ids=st.sets(video_id_strategy, max_size=10),
    playlist_ids=st.lists(video_id_strategy, max_size=10),
)
def test_check_playlist_once_grows_monotonically(known_ids, playlist_ids):
    """downloaded_ids only ever grows (conservation of already-known ids),
    ends up containing every playlist id (idempotent convergence), and the
    boolean result agrees with whether any playlist id was previously
    unknown."""
    downloaded_ids = set(known_ids)
    before = set(downloaded_ids)

    with patch.object(main, "list_playlist_video_ids", lambda _playlist_id: playlist_ids), \
         patch.object(main, "download_best_audio", lambda _video_id: None), \
         patch.object(main, "save_to_history", lambda _video_id: None):
        found_new = main.check_playlist_once(downloaded_ids)

    assert before <= downloaded_ids
    assert downloaded_ids == before | set(playlist_ids)
    assert found_new == bool(set(playlist_ids) - before)


@given(available=st.sets(st.sampled_from(main.JS_RUNTIME_CANDIDATES)))
def test_detect_js_runtime_returns_first_available_candidate_in_order(available):
    """Whichever subset of JS_RUNTIME_CANDIDATES is available on PATH,
    _detect_js_runtime always returns the earliest one in candidate order
    (ordering stability), or None if none are available."""
    with patch("shutil.which", side_effect=lambda name: f"/usr/bin/{name}" if name in available else None):
        result = main._detect_js_runtime()

    expected = next((candidate for candidate in main.JS_RUNTIME_CANDIDATES if candidate in available), None)
    assert result == expected


@given(failure_message=st.text(min_size=1, max_size=200))
def test_download_best_audio_falls_through_on_any_first_failure(failure_message):
    """Whatever the first download option's failure reason (invariant: the
    retry fallback does not depend on parsing or matching specific error
    text), a second, successful attempt reuses the existing
    FFmpegExtractAudio postprocessing rather than a different path."""
    mock_instance = MagicMock()
    mock_instance.extract_info.side_effect = [Exception(failure_message), {"title": "Test Song"}]
    mock_class = MagicMock()
    mock_class.return_value.__enter__ = MagicMock(return_value=mock_instance)
    mock_class.return_value.__exit__ = MagicMock(return_value=False)

    with patch("src.main.yt_dlp.YoutubeDL", mock_class):
        main.download_best_audio("any_video_id")

    assert mock_class.call_count == 2
    retry_opts = mock_class.call_args_list[1][0][0]
    assert any(pp.get("key") == "FFmpegExtractAudio" for pp in retry_opts["postprocessors"])
