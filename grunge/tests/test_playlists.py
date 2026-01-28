from uuid import UUID

from furl import furl
from rest_framework import status
from rest_framework.reverse import reverse as drf_reverse

from grunge.models import Playlist, PlaylistTrack, Track

from . import BaseAPITestCase


class PlaylistTests(BaseAPITestCase):
    def setUp(self):
        # Use tracks from the fixture data
        self.track1 = Track.objects.first()
        self.track2 = Track.objects.all()[1]
        self.track3 = Track.objects.all()[2]

    def test_list_playlists(self):
        # Should be able to fetch the list of playlists.
        # Create some playlists first
        Playlist.objects.create(name="My Playlist 1")
        Playlist.objects.create(name="My Playlist 2")

        url = drf_reverse("playlist-list", kwargs={"version": self.version})
        r = self.client.get(url)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["count"], 2)

    def test_search_playlists(self):
        # Should be able to search for playlists by `name`.
        Playlist.objects.create(name="Rock Classics")
        Playlist.objects.create(name="Grunge Favorites")
        Playlist.objects.create(name="Rock Anthems")

        url = drf_reverse("playlist-list", kwargs={"version": self.version})
        url = furl(url).set({"name": "Rock"}).url
        r = self.client.get(url)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["count"], 2)

    def test_get_playlist(self):
        # Should be able to fetch a playlist by its `uuid`.
        playlist = Playlist.objects.create(name="Test Playlist")
        PlaylistTrack.objects.create(playlist=playlist, track=self.track1, order=0)

        url = drf_reverse(
            "playlist-detail",
            kwargs={"version": self.version, "uuid": playlist.uuid},
        )
        r = self.client.get(url)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["name"], "Test Playlist")
        self.assertEqual(r.data["uuid"], playlist.uuid)
        self.assertEqual(len(r.data["tracks"]), 1)
        self.assertEqual(r.data["tracks"][0]["track_uuid"], str(self.track1.uuid))

    def test_create_playlist(self):
        # Should be able to create a playlist with 0 or more tracks.
        url = drf_reverse("playlist-list", kwargs={"version": self.version})

        # Create empty playlist
        r = self.client.post(url, {"name": "Empty Playlist"})
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["name"], "Empty Playlist")
        self.assertEqual(len(r.data["tracks"]), 0)

        # Create playlist with tracks
        data = {
            "name": "Playlist With Tracks",
            "tracks": [
                {"track_uuid": str(self.track1.uuid), "order": 0},
                {"track_uuid": str(self.track2.uuid), "order": 1},
            ],
        }
        r = self.client.post(url, data, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["name"], "Playlist With Tracks")
        self.assertEqual(len(r.data["tracks"]), 2)
        self.assertEqual(r.data["tracks"][0]["order"], 0)
        self.assertEqual(r.data["tracks"][1]["order"], 1)

    def test_update_playlist(self):
        # Should be able to change a playlist's `name`, and add, remove,
        # or re-order tracks.
        playlist = Playlist.objects.create(name="Original Name")
        PlaylistTrack.objects.create(playlist=playlist, track=self.track1, order=0)
        PlaylistTrack.objects.create(playlist=playlist, track=self.track2, order=1)

        url = drf_reverse(
            "playlist-detail",
            kwargs={"version": self.version, "uuid": playlist.uuid},
        )

        # Update name and reorder tracks (also remove track1, add track3)
        data = {
            "name": "Updated Name",
            "tracks": [
                {"track_uuid": str(self.track3.uuid), "order": 0},
                {"track_uuid": str(self.track2.uuid), "order": 1},
            ],
        }
        r = self.client.put(url, data, format="json")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["name"], "Updated Name")
        self.assertEqual(len(r.data["tracks"]), 2)
        self.assertEqual(r.data["tracks"][0]["track_uuid"], str(self.track3.uuid))
        self.assertEqual(r.data["tracks"][1]["track_uuid"], str(self.track2.uuid))

    def test_delete_playlist(self):
        # Should be able to delete a playlist by `uuid`.
        playlist = Playlist.objects.create(name="To Be Deleted")
        playlist_uuid = playlist.uuid

        url = drf_reverse(
            "playlist-detail",
            kwargs={"version": self.version, "uuid": playlist_uuid},
        )
        r = self.client.delete(url)
        self.assertEqual(r.status_code, status.HTTP_204_NO_CONTENT)

        # Verify it's deleted
        self.assertFalse(Playlist.objects.filter(uuid=playlist_uuid).exists())
