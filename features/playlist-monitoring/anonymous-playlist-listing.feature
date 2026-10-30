# Anonymous Playlist Listing 1
Feature: Anonymous Playlist Listing

Scenario Outline: Anonymous Playlist Listing 1
  Given the playlist "<playlist_id>" contains a new video
  When the service checks the playlist for new videos
  Then the service lists the new video without presenting any authentication credentials

  Examples:
    | playlist_id |
    | PL123       |
