# No Credential Files Required 1
Feature: No Credential Files Required

Scenario: No Credential Files Required 1
  Given no OAuth client secret file, token file, or cookies file exists on disk
  When the service starts monitoring the playlist
  Then the service starts successfully without requesting authentication
