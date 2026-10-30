# Audio Download Retry Options 1
Feature: Audio Download Retry Options

Scenario Outline: Audio Download Retry Options 1
  Given a new video "<video_id>" is found in the playlist
  And the first download option for "<video_id>" fails with a signature solving error
  When the service downloads the best available audio for "<video_id>"
  Then the service tries the next configured download option for "<video_id>"
  And the audio is downloaded successfully using the existing audio extraction post processing
  And the downloaded audio is saved to the download directory

  Examples:
    | video_id |
    | abc123   |
