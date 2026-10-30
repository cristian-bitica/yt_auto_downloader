# mutation-stamp: sha256=c88aa4e87f2a499083fa13d6f0d5b5511dcbe8cf6e8830a98422e8a45b6bb12c
# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T12:18:11.922036831Z","feature_name":"No Credential Files Required","feature_path":"features/playlist-monitoring/no-credential-files-required.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[]}
# acceptance-mutation-manifest-end

# No Credential Files Required 1
Feature: No Credential Files Required

Scenario: No Credential Files Required 1
  Given no OAuth client secret file, token file, or cookies file exists on disk
  When the service starts monitoring the playlist
  Then the service starts successfully without requesting authentication
