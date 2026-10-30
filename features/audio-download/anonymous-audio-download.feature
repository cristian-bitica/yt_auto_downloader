# Anonymous Audio Download 1
Feature: Anonymous Audio Download

Scenario Outline: Anonymous Audio Download 1
  Given a new video "<video_id>" is found in the playlist
  When the service downloads the best available audio for "<video_id>"
  Then the download does not use a cookies file or any stored authentication credentials
  And the downloaded audio is saved to the download directory

  Examples:
    | video_id |
    | abc123   |
