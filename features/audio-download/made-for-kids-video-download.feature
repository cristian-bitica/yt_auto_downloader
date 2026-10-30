# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T12:18:11.838353697Z","feature_name":"Made For Kids Video Download","feature_path":"features/audio-download/made-for-kids-video-download.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[]}
# acceptance-mutation-manifest-end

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
