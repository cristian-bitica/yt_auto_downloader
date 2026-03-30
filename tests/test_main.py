import os
import pytest
from unittest.mock import patch, mock_open, MagicMock

# Import functions from main.py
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

@patch("src.main.YouTube")
def test_download_best_audio_success(mock_youtube):
    """Test downloading the best audio stream successfully."""
    # Setup mock
    mock_yt_instance = MagicMock()
    mock_youtube.return_value = mock_yt_instance
    mock_yt_instance.title = "Test Video"
    
    mock_stream = MagicMock()
    mock_stream.abr = "160kbps"
    mock_yt_instance.streams.filter.return_value.order_by.return_value.desc.return_value.first.return_value = mock_stream
    
    main.download_best_audio("test_video_id")
    
    mock_youtube.assert_called_once_with("https://youtu.be/test_video_id")
    mock_yt_instance.streams.filter.assert_called_once_with(only_audio=True)
    mock_stream.download.assert_called_once_with(output_path=main.DOWNLOAD_DIR)

@patch("src.main.YouTube")
def test_download_best_audio_no_stream(mock_youtube, capsys):
    """Test behavior when no audio stream is found."""
    mock_yt_instance = MagicMock()
    mock_youtube.return_value = mock_yt_instance
    mock_yt_instance.title = "Test Video"
    
    # Simulate no audio stream found
    mock_yt_instance.streams.filter.return_value.order_by.return_value.desc.return_value.first.return_value = None
    
    main.download_best_audio("test_video_id")
    
    # Verify it still called the right things but didn't error out
    mock_youtube.assert_called_once_with("https://youtu.be/test_video_id")
    mock_yt_instance.streams.filter.assert_called_once_with(only_audio=True)
    
    # Check stdout to verify our custom error message
    captured = capsys.readouterr()
    assert "Failed to find any audio stream for Test Video" in captured.out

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
