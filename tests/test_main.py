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


@patch("src.main.os.path.exists")
@patch("src.main.pickle.load")
def test_get_credentials_existing_valid(mock_pickle_load, mock_exists, mocker):
    """Test fetching credentials when a valid token already exists."""
    mock_exists.return_value = True
    mock_creds = MagicMock()
    mock_creds.valid = True
    mock_pickle_load.return_value = mock_creds

    mocker.patch("builtins.open", mock_open())

    creds = main.get_credentials()
    assert creds == mock_creds

