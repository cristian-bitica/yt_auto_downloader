# mutation-stamp: sha256=542bdd3db9cb0f3e2b4b530fcce282dccf970738c6789b795c0ce18332e31271
# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T13:14:51.043080605Z","feature_name":"Made For Kids Video Download","feature_path":"features/audio-download/made-for-kids-video-download.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[{"index":0,"name":"Made For Kids Video Download 1","scenario_hash":"2369984d8c428e89c9d2b28c6eaf3d952642ff4fbcb4458fa9819e4967e87f0f","mutation_count":1,"result":{"Total":1,"Killed":1,"Survived":0,"Errors":0},"tested_at":"2026-10-30T13:14:51.043080605Z"}]}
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
