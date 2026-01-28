from furl import furl
from rest_framework import serializers
from rest_framework.reverse import reverse as drf_reverse

from .fields import UUIDHyperlinkedIdentityField
from .models import Album, Artist, Playlist, PlaylistTrack, Track


class TrackAlbumArtistSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="artist-detail")

    class Meta:
        model = Artist
        fields = ("uuid", "url", "name")


class TrackAlbumSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="album-detail")
    artist = TrackAlbumArtistSerializer()

    class Meta:
        model = Album
        fields = ("uuid", "url", "name", "artist")


class TrackSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="track-detail")
    album = TrackAlbumSerializer()

    class Meta:
        model = Track
        fields = ("uuid", "url", "name", "number", "album")


class AlbumTrackSerializer(TrackSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="track-detail")

    class Meta:
        model = Track
        fields = ("uuid", "url", "name", "number")


class AlbumArtistSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="artist-detail")

    class Meta:
        model = Artist
        fields = ("uuid", "url", "name")


class AlbumSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="album-detail")
    artist = AlbumArtistSerializer()
    tracks = AlbumTrackSerializer(many=True)

    class Meta:
        model = Album
        fields = ("uuid", "url", "name", "year", "artist", "tracks")


class ArtistSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="artist-detail")
    albums_url = serializers.SerializerMethodField()

    class Meta:
        model = Artist
        fields = ("uuid", "url", "name", "albums_url")

    def get_albums_url(self, artist):
        path = drf_reverse("album-list", request=self.context["request"])
        return furl(path).set({"artist_uuid": artist.uuid}).url


class PlaylistTrackSerializer(serializers.ModelSerializer):
    track_uuid = serializers.UUIDField(source="track.uuid", read_only=True)
    track_url = serializers.SerializerMethodField()
    track_name = serializers.CharField(source="track.name", read_only=True)
    track_number = serializers.IntegerField(source="track.number", read_only=True)
    album_name = serializers.CharField(source="track.album.name", read_only=True)
    artist_name = serializers.CharField(
        source="track.album.artist.name", read_only=True
    )

    class Meta:
        model = PlaylistTrack
        fields = (
            "order",
            "track_uuid",
            "track_url",
            "track_name",
            "track_number",
            "album_name",
            "artist_name",
        )

    def get_track_url(self, playlist_track):
        request = self.context.get("request")
        return drf_reverse(
            "track-detail",
            kwargs={"version": "v1", "uuid": playlist_track.track.uuid},
            request=request,
        )


class PlaylistTrackWriteSerializer(serializers.Serializer):
    track_uuid = serializers.UUIDField()
    order = serializers.IntegerField(min_value=0)


class PlaylistSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="playlist-detail")
    tracks = PlaylistTrackSerializer(
        source="playlist_tracks", many=True, read_only=True
    )

    class Meta:
        model = Playlist
        fields = ("uuid", "url", "name", "tracks")


class PlaylistWriteSerializer(serializers.ModelSerializer):
    uuid = serializers.ReadOnlyField()
    url = UUIDHyperlinkedIdentityField(view_name="playlist-detail")
    tracks = PlaylistTrackWriteSerializer(many=True, required=False)

    class Meta:
        model = Playlist
        fields = ("uuid", "url", "name", "tracks")

    def create(self, validated_data):
        tracks_data = validated_data.pop("tracks", [])
        playlist = Playlist.objects.create(**validated_data)
        self._save_tracks(playlist, tracks_data)
        return playlist

    def update(self, instance, validated_data):
        tracks_data = validated_data.pop("tracks", None)
        instance.name = validated_data.get("name", instance.name)
        instance.save()
        if tracks_data is not None:
            instance.playlist_tracks.all().delete()
            self._save_tracks(instance, tracks_data)
        return instance

    def _save_tracks(self, playlist, tracks_data):
        for track_entry in tracks_data:
            track = Track.objects.get(uuid=track_entry["track_uuid"])
            PlaylistTrack.objects.create(
                playlist=playlist, track=track, order=track_entry["order"]
            )

    def to_representation(self, instance):
        serializer = PlaylistSerializer(instance, context=self.context)
        return serializer.data
