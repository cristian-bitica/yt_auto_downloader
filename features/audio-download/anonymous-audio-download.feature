# Anonymous Audio Download 1
Feature: Anonymous Audio Download

Scenario Outline: Anonymous Audio Download 1
  Given a new video "<video_id>" is found in the playlist
  When the service downloads the best available audio for "<video_id>"
  Then the service downloads the best available video for "<video_id>" without presenting any authentication credentials
  And the service runs a follow-up command to extract the audio from the downloaded video
  And the extracted audio is saved to the download directory

  Examples:
    | video_id |
    | abc123   |
