import os
from unittest.mock import mock_open, patch

import pytest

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


def test_download_best_audio_success(mock_ydl):
    """Test that yt-dlp is called with the correct options and downloads successfully."""
    mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    assert main.download_best_audio("test_video_id") is True

    # Verify yt-dlp was called with the correct URL
    mock_ydl_instance.extract_info.assert_called_once_with(
        "https://youtu.be/test_video_id", download=True
    )

    # Verify the options passed to YoutubeDL include best audio and ffmpeg post-processor
    called_opts = mock_ydl_class.call_args[0][0]
    assert called_opts["format"] == "bestaudio"
    assert called_opts["postprocessors"][0]["key"] == "FFmpegExtractAudio"
    assert called_opts["postprocessors"][0]["preferredcodec"] == "mp3"


def test_download_best_audio_does_not_use_cookies_or_credentials(mock_ydl):
    """Downloads must be fully anonymous: no cookies file and no auth options passed to yt-dlp."""
    mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    called_opts = mock_ydl_class.call_args[0][0]
    assert "cookiefile" not in called_opts
    assert "username" not in called_opts
    assert "password" not in called_opts


def test_download_best_audio_handles_exception(mock_ydl, capsys):
    """Test that download errors are caught and logged without crashing the service."""
    _mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.side_effect = Exception("Network error")

    # Should not raise — the service must keep running even if one download fails
    assert main.download_best_audio("bad_video_id") is False

    captured = capsys.readouterr()
    assert "Failed to download" in captured.out
    assert "Network error" in captured.out


def test_list_playlist_video_ids_success(mock_ydl):
    """Playlist listing uses yt-dlp flat extraction and returns video ids anonymously."""
    mock_ydl_class, mock_ydl_instance = mock_ydl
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


def test_list_playlist_video_ids_no_entries(mock_ydl):
    """An empty or missing playlist returns an empty list instead of raising."""
    _mock_ydl_class, mock_ydl_instance = mock_ydl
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


def test_download_best_audio_leaves_player_clients_to_yt_dlp(mock_ydl):
    """yt-dlp's default clients serve made-for-kids videos and need no PO token."""
    mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    assert mock_ydl_class.call_count == 1
    assert "extractor_args" not in mock_ydl_class.call_args[0][0]


def test_download_best_audio_rejects_combined_video_streams(mock_ydl):
    """No fallback to "best": it would save low quality audio from a combined stream."""
    mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    assert "best" not in mock_ydl_class.call_args[0][0]["format"].replace("bestaudio", "")


def test_download_best_audio_throttles_requests(mock_ydl):
    """Downloads sleep between requests to stay under YouTube's rate limit."""
    mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.return_value = {"title": "Test Song"}

    main.download_best_audio("test_video_id")

    called_opts = mock_ydl_class.call_args[0][0]
    assert called_opts["sleep_interval"] >= 5
    assert called_opts["max_sleep_interval"] >= called_opts["sleep_interval"]
    assert called_opts["sleep_interval_requests"] >= 1


@pytest.mark.parametrize(
    "message",
    [
        "Sign in to confirm you're not a bot",
        "All player responses are invalid. Your IP is likely being blocked by Youtube",
        "This content isn't available, try again later",
        "HTTP Error 429: Too Many Requests",
    ],
)
def test_download_best_audio_reraises_block_errors(mock_ydl, message):
    """Errors about this IP must reach the monitor loop so it can back off."""
    _mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.side_effect = Exception(message)

    with pytest.raises(Exception, match="."):
        main.download_best_audio("test_video_id")


@pytest.mark.parametrize(
    "message",
    [
        "Sign in to confirm your age",
        "This video is not available",
        "Requested format is not available",
        "HTTP Error 403: Forbidden",
    ],
)
def test_download_best_audio_treats_video_errors_as_failures(mock_ydl, message):
    """A problem with one video, including an age gate, must not pause the service."""
    _mock_ydl_class, mock_ydl_instance = mock_ydl
    mock_ydl_instance.extract_info.side_effect = Exception(message)

    assert main.download_best_audio("test_video_id") is False


@patch("src.main.list_playlist_video_ids", return_value=["vid"])
@patch("src.main.download_best_audio", return_value=False)
def test_check_playlist_once_does_not_record_failed_download(mock_download, mock_list_ids):
    """A failed download must stay out of history so that it can be retried."""
    downloaded_ids = set()

    assert main.check_playlist_once(downloaded_ids) is True

    assert downloaded_ids == set()
    assert main.load_history() == set()


@patch("src.main.list_playlist_video_ids", return_value=["vid"])
@patch("src.main.download_best_audio", return_value=True)
def test_check_playlist_once_records_successful_download(mock_download, mock_list_ids):
    """A successful download is remembered in memory and in the history file."""
    downloaded_ids = set()

    main.check_playlist_once(downloaded_ids)

    assert downloaded_ids == {"vid"}
    assert main.load_history() == {"vid"}


@patch("src.main.time.time")
@patch("src.main.list_playlist_video_ids", return_value=["vid"])
@patch("src.main.download_best_audio", return_value=False)
def test_failed_video_is_retried_with_backoff_then_given_up(mock_download, mock_list_ids, mock_time):
    """Retries double in delay and stop at MAX_DOWNLOAD_ATTEMPTS."""
    failures = {}
    now = 1000
    mock_time.return_value = now

    for attempt in range(main.MAX_DOWNLOAD_ATTEMPTS):
        main.check_playlist_once(set(), failures)
        assert mock_download.call_count == attempt + 1

        # Not retried just before the backoff expires
        delay = main.RETRY_BACKOFF_SECONDS * 2**attempt
        mock_time.return_value = now + delay - 1
        main.check_playlist_once(set(), failures)
        assert mock_download.call_count == attempt + 1

        now += delay
        mock_time.return_value = now

    # Given up: never attempted again, however long it has been
    mock_time.return_value = now + 10**9
    assert main.check_playlist_once(set(), failures) is False
    assert mock_download.call_count == main.MAX_DOWNLOAD_ATTEMPTS


@patch("src.main.time.time", return_value=1000)
@patch("src.main.list_playlist_video_ids", return_value=["vid"])
@patch("src.main.download_best_audio", return_value=True)
def test_successful_retry_clears_failure(mock_download, mock_list_ids, mock_time):
    """A video that eventually succeeds no longer has a failure record."""
    failures = {"vid": {"attempts": 2, "next_attempt_at": 0}}

    main.check_playlist_once(set(), failures)

    assert failures == {}


@patch("src.main.list_playlist_video_ids", return_value=["first", "second"])
@patch("src.main.download_best_audio", side_effect=Exception("not a bot"))
def test_check_playlist_once_stops_at_block_error(mock_download, mock_list_ids):
    """No further videos are requested once YouTube has signalled a block."""
    failures = {}

    with pytest.raises(Exception, match="not a bot"):
        main.check_playlist_once(set(), failures)

    mock_download.assert_called_once_with("first")
    assert failures == {}


@patch("src.main.time.sleep", side_effect=[None, KeyboardInterrupt])
@patch("src.main.check_prerequisites")
@patch("src.main.check_playlist_once")
def test_monitor_playlist_backs_off_after_block(mock_check, mock_prereqs, mock_sleep):
    """A block error extends the next sleep; the following check sleeps normally again."""
    mock_check.side_effect = [Exception("HTTP Error 429"), True]

    with pytest.raises(KeyboardInterrupt):
        main.monitor_playlist()

    assert [call.args[0] for call in mock_sleep.call_args_list] == [
        main.BLOCKED_BACKOFF_SECONDS,
        main.CHECK_INTERVAL_SECONDS,
    ]


@patch("src.main.time.sleep", side_effect=KeyboardInterrupt)
@patch("src.main.check_prerequisites")
@patch("src.main.check_playlist_once", side_effect=Exception("Network error"))
def test_monitor_playlist_keeps_normal_interval_on_other_errors(mock_check, mock_prereqs, mock_sleep):
    """Ordinary errors do not trigger the long backoff."""
    with pytest.raises(KeyboardInterrupt):
        main.monitor_playlist()

    mock_sleep.assert_called_once_with(main.CHECK_INTERVAL_SECONDS)


def test_check_prerequisites_exits_when_a_tool_is_missing(tmp_path, monkeypatch):
    """Missing deno or ffmpeg stops startup, before any request reaches YouTube."""
    monkeypatch.chdir(tmp_path)
    with patch("shutil.which", side_effect=lambda name: None if name == "deno" else "/bin/x"):
        with pytest.raises(SystemExit, match="deno"):
            main.check_prerequisites()


def test_check_prerequisites_exits_when_a_directory_is_not_writable(tmp_path, monkeypatch):
    """Unwritable mounted directories stop startup with a clear message."""
    monkeypatch.chdir(tmp_path)
    with patch("shutil.which", return_value="/bin/x"), patch("os.access", return_value=False):
        with pytest.raises(SystemExit, match="not writable"):
            main.check_prerequisites()


def test_check_prerequisites_creates_directories(tmp_path, monkeypatch):
    """The audio and data directories are created when they are missing."""
    monkeypatch.chdir(tmp_path)
    with patch("src.main.HISTORY_FILE", os.path.join("data", "history.txt")), patch(
        "shutil.which", return_value="/bin/x"
    ):
        main.check_prerequisites()

    assert (tmp_path / main.DOWNLOAD_DIR).is_dir()
    assert (tmp_path / "data").is_dir()
