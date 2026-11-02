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
    failing_ids=st.sets(video_id_strategy, max_size=10),
)
def test_check_playlist_once_records_only_successes(known_ids, playlist_ids, failing_ids):
    """downloaded_ids only ever grows (conservation of already-known ids) and
    gains exactly the playlist ids whose download succeeded; a failed id is
    never recorded as downloaded. The boolean result agrees with whether any
    playlist id was previously unknown."""
    downloaded_ids = set(known_ids)
    before = set(downloaded_ids)
    saved = []

    with patch.object(main, "list_playlist_video_ids", lambda _playlist_id: playlist_ids), \
         patch.object(main, "download_best_audio", lambda video_id: video_id not in failing_ids), \
         patch.object(main, "save_to_history", saved.append):
        found_new = main.check_playlist_once(downloaded_ids)

    new_ids = set(playlist_ids) - before
    assert downloaded_ids == before | (new_ids - failing_ids)
    assert set(saved) == new_ids - failing_ids
    assert found_new == bool(new_ids)


@given(message=st.text(max_size=200))
def test_download_best_audio_never_raises_for_non_block_errors(message):
    """Whatever the failure text, the result is either a False return or, only
    for errors classified as a block, a re-raise for the monitor loop."""
    mock_instance = MagicMock()
    mock_instance.extract_info.side_effect = Exception(message)
    mock_class = MagicMock()
    mock_class.return_value.__enter__ = MagicMock(return_value=mock_instance)
    mock_class.return_value.__exit__ = MagicMock(return_value=False)

    with patch("src.main.yt_dlp.YoutubeDL", mock_class):
        if main._is_blocked_error(message):
            try:
                main.download_best_audio("any_video_id")
                raise AssertionError("block error was swallowed")
            except Exception as e:
                assert str(e) == message
        else:
            assert main.download_best_audio("any_video_id") is False
