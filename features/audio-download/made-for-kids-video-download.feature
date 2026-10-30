# Made For Kids Video Download 1
Feature: Made For Kids Video Download

Scenario Outline: Made For Kids Video Download 1
  Given a new video "<video_id>" marked as made for kids is found in the playlist
  When the service downloads the best available audio for "<video_id>" using the tv_samsung player client with an available JavaScript runtime
  Then the audio is downloaded successfully without presenting any authentication credentials
  And the downloaded audio is saved to the download directory

  Examples:
    | video_id |
    | kids123  |
