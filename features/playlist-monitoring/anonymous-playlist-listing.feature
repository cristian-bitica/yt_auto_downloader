# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T12:15:48.966438853Z","feature_name":"Anonymous Playlist Listing","feature_path":"features/playlist-monitoring/anonymous-playlist-listing.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[]}
# acceptance-mutation-manifest-end

# Anonymous Playlist Listing 1
Feature: Anonymous Playlist Listing

Scenario Outline: Anonymous Playlist Listing 1
  Given the playlist "<playlist_id>" contains a new video
  When the service checks the playlist for new videos
  Then the service lists the new video without presenting any authentication credentials

  Examples:
    | playlist_id |
    | PL123       |
