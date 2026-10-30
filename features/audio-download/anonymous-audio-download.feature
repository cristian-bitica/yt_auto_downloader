# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T12:18:11.444386029Z","feature_name":"Anonymous Audio Download","feature_path":"features/audio-download/anonymous-audio-download.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[]}
# acceptance-mutation-manifest-end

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
