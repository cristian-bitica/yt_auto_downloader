# mutation-stamp: sha256=10c09865000df7954f385ed004a3e864856b15934e1cddc6a4867046b236416d
# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T13:14:51.096125028Z","feature_name":"Audio Download Retry Options","feature_path":"features/audio-download/audio-download-retry-options.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[{"index":0,"name":"Audio Download Retry Options 1","scenario_hash":"ffd426c8141db56ffb3e143b523303840242b3e6236635703d02efdbb7fc6cc4","mutation_count":1,"result":{"Total":1,"Killed":1,"Survived":0,"Errors":0},"tested_at":"2026-10-30T13:14:46.134060891Z"}]}
# acceptance-mutation-manifest-end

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
