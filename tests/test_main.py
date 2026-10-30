import os
import pytest
from unittest.mock import patch, mock_open, MagicMock, call

import src.main as main


def test_load_history_no_file(mocker):
    """Test loading history when the file doesn't exist."""
    mocker.patch("os.path.exists", return_value=False)
    history = main.load_history()
    assert history == set()


def test_load_history_with_file(mocker):
    """Test loading history when the file exists with data."""
    mocker.patch("os.path.exists", return_value=True)
    mock_file_content = "video1\nvideo2\n"
    mocker.patch("builtins.open", mock_open(read_data=mock_file_content))
    history = main.load_history()
    assert history == {"video1", "video2"}


def test_save_to_history(mocker):
    """Test saving a video ID to the history file."""
    m_open = mocker.patch("builtins.open", mock_open())
    main.save_to_history("video3")
    m_open.assert_called_once_with(main.HISTORY_FILE, "a")
    m_open().write.assert_called_once_with("video3\n")


@patch("src.main.yt_dlp.YoutubeDL")
def test_download_best_audio_success(mock_ydl_class):
    """Test that yt-dlp is called with the correct options and downloads successfully."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    # Verify yt-dlp was called with the correct URL
    mock_ydl_instance.extract_info.assert_called_once_with(
        "https://youtu.be/test_video_id", download=True
    )

    # Verify the options passed to YoutubeDL include best audio and ffmpeg post-processor
    called_opts = mock_ydl_class.call_args[0][0]
    assert called_opts["format"] == "bestaudio/best"
    assert called_opts["postprocessors"][0]["key"] == "FFmpegExtractAudio"
    assert called_opts["postprocessors"][0]["preferredcodec"] == "mp3"


@patch("src.main.yt_dlp.YoutubeDL")
def test_download_best_audio_does_not_use_cookies_or_credentials(mock_ydl_class):
    """Downloads must be fully anonymous: no cookies file and no auth options passed to yt-dlp."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    called_opts = mock_ydl_class.call_args[0][0]
    assert "cookiefile" not in called_opts
    assert "username" not in called_opts
    assert "password" not in called_opts


@patch("src.main.yt_dlp.YoutubeDL")
def test_download_best_audio_handles_exception(mock_ydl_class, capsys):
    """Test that download errors are caught and logged without crashing the service."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.side_effect = Exception("Network error")

    # Should not raise — the service must keep running even if one download fails
    main.download_best_audio("bad_video_id")

    captured = capsys.readouterr()
    assert "Failed to download" in captured.out
    assert "Network error" in captured.out


@patch("src.main.yt_dlp.YoutubeDL")
def test_list_playlist_video_ids_success(mock_ydl_class):
    """Playlist listing uses yt-dlp flat extraction and returns video ids anonymously."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.return_value = {
        "entries": [{"id": "vid1"}, {"id": "vid2"}, None]
    }

    video_ids = main.list_playlist_video_ids("PL123")

    mock_ydl_instance.extract_info.assert_called_once_with(
        "https://www.youtube.com/playlist?list=PL123", download=False
    )
    called_opts = mock_ydl_class.call_args[0][0]
    assert called_opts["extract_flat"] is True
    assert "cookiefile" not in called_opts
    assert "username" not in called_opts
    assert video_ids == ["vid1", "vid2"]


@patch("src.main.yt_dlp.YoutubeDL")
def test_list_playlist_video_ids_no_entries(mock_ydl_class):
    """An empty or missing playlist returns an empty list instead of raising."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.return_value = {}

    assert main.list_playlist_video_ids("PL123") == []


def test_no_authentication_helpers_remain():
    """The module must not expose OAuth/cookie-based credential helpers or file constants."""
    assert not hasattr(main, "get_credentials")
    assert not hasattr(main, "COOKIES_FILE")
    assert not hasattr(main, "CLIENT_SECRET_FILE")
    assert not hasattr(main, "TOKEN_FILE")


@patch("src.main.list_playlist_video_ids")
@patch("src.main.download_best_audio")
def test_check_playlist_once_downloads_new_videos(mock_download, mock_list_ids):
    """A single monitoring pass downloads only videos not already in history."""
    mock_list_ids.return_value = ["known", "new_video"]

    found_new = main.check_playlist_once({"known"})

    mock_download.assert_called_once_with("new_video")
    assert found_new is True


@patch("src.main.list_playlist_video_ids")
@patch("src.main.download_best_audio")
def test_check_playlist_once_no_new_videos(mock_download, mock_list_ids):
    """When every playlist video is already known, nothing is downloaded."""
    mock_list_ids.return_value = ["known"]

    found_new = main.check_playlist_once({"known"})

    mock_download.assert_not_called()
    assert found_new is False


@patch("shutil.which")
def test_detect_js_runtime_prefers_first_available_candidate(mock_which):
    """The first JS runtime candidate found on PATH is returned."""
    mock_which.side_effect = lambda name: "/usr/bin/node" if name == "node" else None

    assert main._detect_js_runtime() == "node"


@patch("shutil.which", return_value=None)
def test_detect_js_runtime_returns_none_when_unavailable(mock_which):
    """No external JS runtime on PATH yields None."""
    assert main._detect_js_runtime() is None


@patch("src.main._detect_js_runtime", return_value="deno")
@patch("src.main.yt_dlp.YoutubeDL")
def test_download_best_audio_retries_with_tv_samsung_after_default_failure(mock_ydl_class, mock_detect):
    """yt-dlp cannot download made-for-kids videos with the default client.

    A failed default attempt must be retried once using the tv_samsung
    player client (with an available external JS runtime for signature
    decoding) before giving up, without presenting any stored credentials.
    """
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.side_effect = [
        Exception("This video is not available"),
        {"title": "Kids Song"},
    ]

    main.download_best_audio("kids123")

    assert mock_ydl_class.call_count == 2
    first_opts, retry_opts = (call_args[0][0] for call_args in mock_ydl_class.call_args_list)
    assert "extractor_args" not in first_opts

    extractor_args = retry_opts["extractor_args"]["youtube"]
    assert extractor_args["player_client"] == ["tv_samsung"]
    assert extractor_args["jsi"] == ["deno"]
    assert "cookiefile" not in retry_opts
    assert "username" not in retry_opts
    assert "password" not in retry_opts


@patch("src.main._detect_js_runtime", return_value=None)
@patch("src.main.yt_dlp.YoutubeDL")
def test_download_best_audio_retry_without_js_runtime_omits_jsi(mock_ydl_class, mock_detect):
    """When no external JS runtime is available, jsi is omitted but the client still applies."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.side_effect = [
        Exception("This video is not available"),
        {"title": "Kids Song"},
    ]

    main.download_best_audio("kids123")

    retry_opts = mock_ydl_class.call_args_list[1][0][0]
    extractor_args = retry_opts["extractor_args"]["youtube"]
    assert extractor_args["player_client"] == ["tv_samsung"]
    assert "jsi" not in extractor_args


@patch("src.main.yt_dlp.YoutubeDL")
def test_download_best_audio_default_has_no_extractor_args(mock_ydl_class):
    """A successful default-client download never sets extractor_args and does not retry."""
    mock_ydl_instance = MagicMock()
    mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
    mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    assert mock_ydl_class.call_count == 1
    called_opts = mock_ydl_class.call_args[0][0]
    assert "extractor_args" not in called_opts




