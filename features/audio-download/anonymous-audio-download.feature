# mutation-stamp: sha256=ff5cadc9dbe9a11379926b613d18365520e39f5b990b7711f81bfa637e3bf2af
# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T13:14:51.157566098Z","feature_name":"Anonymous Audio Download","feature_path":"features/audio-download/anonymous-audio-download.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[{"index":0,"name":"Anonymous Audio Download 1","scenario_hash":"bfb6b11495b3a3d8afee5dff7fe45cf42a51e20f8de3910b478d176d0451900a","mutation_count":1,"result":{"Total":1,"Killed":1,"Survived":0,"Errors":0},"tested_at":"2026-10-30T13:14:51.157566098Z"}]}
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
