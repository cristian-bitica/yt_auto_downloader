"""Step handler registry for generated acceptance tests.

Each handler is matched against a step's literal text (after example-value
substitution) using a regular expression. Parameters captured by named
groups are passed as keyword arguments to the handler. This keeps step
definitions regex-driven by default, per the acceptance pipeline convention:
one handler per step *shape*, reused across differing example values.

Handlers call directly into ``src.main`` so acceptance coverage exercises the
real domain logic rather than re-implementing it here.
"""

import os
import re
from contextlib import ExitStack
from unittest.mock import MagicMock, patch

import src.main as main


class Context:
    """Shared, per-scenario state plus patch lifecycle management."""

    def __init__(self):
        self.data = {}
        self.exit_stack = ExitStack()

    def close(self):
        self.exit_stack.close()


STEP_REGISTRY = []


def step(pattern):
    """Register a handler for steps whose text matches ``pattern``."""
    compiled = re.compile(pattern)

    def decorator(fn):
        STEP_REGISTRY.append((compiled, fn))
        return fn

    return decorator


def run_scenario(steps):
    """Execute an ordered list of {"keyword", "text"} step dicts."""
    ctx = Context()
    try:
        for step_data in steps:
            text = step_data["text"]
            for pattern, handler in STEP_REGISTRY:
                match = pattern.match(text)
                if match:
                    handler(ctx, **match.groupdict())
                    break
            else:
                raise AssertionError(f"No step handler matched: {text!r}")
    finally:
        ctx.close()


def _patch_youtube_dl(ctx, return_value=None, side_effect=None):
    """Patch yt_dlp.YoutubeDL for the remainder of the scenario and return the mock class.

    Exactly one of ``return_value`` (a single extract_info result) or
    ``side_effect`` (an ordered sequence of results/exceptions, for retry
    scenarios) should be given.
    """
    mock_instance = MagicMock()
    if side_effect is not None:
        mock_instance.extract_info.side_effect = side_effect
    else:
        mock_instance.extract_info.return_value = return_value
    mock_class = MagicMock()
    mock_class.return_value.__enter__ = MagicMock(return_value=mock_instance)
    mock_class.return_value.__exit__ = MagicMock(return_value=False)
    ctx.exit_stack.enter_context(patch("src.main.yt_dlp.YoutubeDL", mock_class))
    return mock_class, mock_instance


@step(r'^a new video "(?P<video_id>[^"]+)" is found in the playlist$')
def given_new_video_in_playlist(ctx, video_id):
    ctx.data["video_id"] = video_id


@step(r'^the service downloads the best available audio for "(?P<video_id>[^"]+)"$')
def when_service_downloads_best_audio(ctx, video_id):
    mock_class, mock_instance = _patch_youtube_dl(ctx, {"title": "Test Song"})

    main.download_best_audio(video_id)

    ctx.data["download_ydl_opts"] = mock_class.call_args[0][0]
    ctx.data["download_extract_info_call"] = mock_instance.extract_info.call_args
    ctx.data["download_extract_info_mock"] = mock_instance.extract_info


@step(r"^the download does not use a cookies file or any stored authentication credentials$")
def then_download_is_anonymous(ctx):
    opts = ctx.data["download_ydl_opts"]
    assert "cookiefile" not in opts
    assert "username" not in opts
    assert "password" not in opts
    assert not hasattr(main, "get_credentials")


@step(r"^the downloaded audio is saved to the download directory$")
def then_audio_saved_to_download_directory(ctx):
    opts = ctx.data["download_ydl_opts"]
    assert opts["outtmpl"].startswith(main.DOWNLOAD_DIR + os.sep)
    args, kwargs = ctx.data["download_extract_info_call"]
    assert kwargs.get("download") is True
    assert args[0] == f"https://youtu.be/{ctx.data['video_id']}"


@step(r'^the first download attempt for "(?P<video_id>[^"]+)" fails with a signature solving error$')
def given_first_attempt_fails_with_signature_error(ctx, video_id):
    ctx.data["video_id"] = video_id


@step(r"^the service checks the playlist again after the retry delay$")
def when_service_checks_playlist_again_after_delay(ctx):
    """Run two real monitoring passes, the second once the backoff has expired."""
    video_id = ctx.data["video_id"]
    mock_class, mock_instance = _patch_youtube_dl(
        ctx,
        side_effect=[
            {"entries": [{"id": video_id}]},
            Exception("ERROR: Signature extraction failed: Some formats may be missing"),
            {"entries": [{"id": video_id}]},
            {"title": "Test Song"},
        ],
    )
    saved = []
    ctx.exit_stack.enter_context(patch("src.main.save_to_history", saved.append))
    downloaded_ids = set()
    failures = {}

    main.check_playlist_once(downloaded_ids, failures)
    ctx.data["recorded_after_first_attempt"] = set(downloaded_ids) | set(saved)

    failures[video_id]["next_attempt_at"] = 0
    main.check_playlist_once(downloaded_ids, failures)

    ctx.data["recorded_after_retry"] = set(saved)
    ctx.data["download_ydl_opts"] = mock_class.call_args_list[-1][0][0]
    ctx.data["download_extract_info_call"] = mock_instance.extract_info.call_args_list[-1]


@step(r'^"(?P<video_id>[^"]+)" is only recorded as downloaded after the successful attempt$')
def then_only_recorded_after_success(ctx, video_id):
    assert ctx.data["recorded_after_first_attempt"] == set()
    assert ctx.data["recorded_after_retry"] == {video_id}


@step(r"^the audio is downloaded successfully using the existing audio extraction post processing$")
def then_audio_downloaded_with_existing_postprocessing(ctx):
    opts = ctx.data["download_ydl_opts"]
    postprocessors = opts.get("postprocessors", [])
    assert any(pp.get("key") == "FFmpegExtractAudio" for pp in postprocessors)


@step(r'^a new video "(?P<video_id>[^"]+)" marked as made for kids is found in the playlist$')
def given_made_for_kids_video_in_playlist(ctx, video_id):
    ctx.data["video_id"] = video_id


@step(
    r'^the service downloads the best available audio for "(?P<video_id>[^"]+)" '
    r"using yt-dlp's default player clients with a JavaScript runtime available$"
)
def when_service_downloads_made_for_kids_audio(ctx, video_id):
    """yt-dlp's default clients serve made-for-kids videos when a JS runtime is
    available, so the service neither selects a client nor needs to know the
    video is made for kids up front.
    """
    assert "deno" in main.REQUIRED_TOOLS
    mock_class, mock_instance = _patch_youtube_dl(ctx, {"title": "Kids Song"})

    main.download_best_audio(video_id)

    ctx.data["download_ydl_opts"] = mock_class.call_args[0][0]
    ctx.data["download_extract_info_call"] = mock_instance.extract_info.call_args


@step(r"^the audio is downloaded successfully without presenting any authentication credentials$")
def then_made_for_kids_audio_downloaded_without_credentials(ctx):
    opts = ctx.data["download_ydl_opts"]
    assert "cookiefile" not in opts
    assert "username" not in opts
    assert "password" not in opts
    assert "extractor_args" not in opts


@step(r'^the playlist "(?P<playlist_id>[^"]+)" contains a new video$')
def given_playlist_contains_new_video(ctx, playlist_id):
    ctx.data["playlist_id"] = playlist_id
    ctx.data["expected_video_id"] = "new_video_1"
    mock_class, mock_instance = _patch_youtube_dl(
        ctx, {"entries": [{"id": ctx.data["expected_video_id"]}]}
    )
    ctx.data["list_mock_ydl_class"] = mock_class
    ctx.data["list_mock_ydl_instance"] = mock_instance


@step(r"^the service checks the playlist for new videos$")
def when_service_checks_playlist(ctx):
    ctx.data["video_ids"] = main.list_playlist_video_ids(ctx.data["playlist_id"])
    ctx.data["list_ydl_opts"] = ctx.data["list_mock_ydl_class"].call_args[0][0]
    ctx.data["list_extract_info_call"] = ctx.data["list_mock_ydl_instance"].extract_info.call_args


@step(r"^the service lists the new video without presenting any authentication credentials$")
def then_lists_video_without_credentials(ctx):
    assert ctx.data["expected_video_id"] in ctx.data["video_ids"]
    opts = ctx.data["list_ydl_opts"]
    assert "cookiefile" not in opts
    assert "username" not in opts
    assert not hasattr(main, "get_credentials")
    args, _kwargs = ctx.data["list_extract_info_call"]
    playlist_id = ctx.data["playlist_id"]
    assert args[0] == f"https://www.youtube.com/playlist?list={playlist_id}"


@step(r"^no OAuth client secret file, token file, or cookies file exists on disk$")
def given_no_credential_files_on_disk(ctx):
    ctx.data["downloaded_ids"] = set()
    assert not hasattr(main, "get_credentials")
    assert not hasattr(main, "COOKIES_FILE")
    assert not hasattr(main, "CLIENT_SECRET_FILE")
    assert not hasattr(main, "TOKEN_FILE")


@step(r"^the service starts monitoring the playlist$")
def when_service_starts_monitoring(ctx):
    _patch_youtube_dl(ctx, {"entries": []})
    try:
        main.check_playlist_once(ctx.data["downloaded_ids"])
        ctx.data["started_without_error"] = True
    except Exception as exc:  # noqa: BLE001 - captured for the Then step
        ctx.data["started_without_error"] = False
        ctx.data["start_error"] = exc


@step(r"^the service starts successfully without requesting authentication$")
def then_starts_successfully_without_auth(ctx):
    assert ctx.data.get("started_without_error") is True, ctx.data.get("start_error")
