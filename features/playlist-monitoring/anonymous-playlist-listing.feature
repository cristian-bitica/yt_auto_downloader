# mutation-stamp: sha256=44f89bc2a6c0a44c69b344c65efaeb0a144cdd17bcfacdd2d5b611a61bc19714
# acceptance-mutation-manifest-begin
# {"version":1,"tested_at":"2026-10-30T13:14:51.274944515Z","feature_name":"Anonymous Playlist Listing","feature_path":"features/playlist-monitoring/anonymous-playlist-listing.feature","background_hash":"74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b","implementation_hash":"unknown","scenarios":[{"index":0,"name":"Anonymous Playlist Listing 1","scenario_hash":"88e137c253bf42d07e70cfa2007628994a4562b40a879a601d16cd3370ace95f","mutation_count":1,"result":{"Total":1,"Killed":1,"Survived":0,"Errors":0},"tested_at":"2026-10-30T13:14:51.274944515Z"}]}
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
