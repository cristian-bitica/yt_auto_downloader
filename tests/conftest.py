from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_ydl():
    """Patch ``src.main.yt_dlp.YoutubeDL`` as a context manager.

    Yields ``(mock_class, mock_instance)``. The caller sets
    ``mock_instance.extract_info.return_value`` (or ``side_effect``) before
    invoking the code under test, then can inspect ``mock_class.call_args``
    for the options passed to ``YoutubeDL``.
    """
    with patch("src.main.yt_dlp.YoutubeDL") as mock_class:
        mock_instance = MagicMock()
        mock_class.return_value.__enter__ = MagicMock(return_value=mock_instance)
        mock_class.return_value.__exit__ = MagicMock(return_value=False)
        yield mock_class, mock_instance


@pytest.fixture(autouse=True)
def isolated_history_file(tmp_path):
    """Keep tests from writing to the real download history."""
    with patch("src.main.HISTORY_FILE", str(tmp_path / "history.txt")):
        yield
