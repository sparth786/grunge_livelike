from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic.base import RedirectView
from rest_framework.routers import DefaultRouter

from .views import (
    PlaylistAddTrackView,
    PlaylistCreateView,
    PlaylistDeleteView,
    PlaylistDetailView,
    PlaylistListView,
    PlaylistRemoveTrackView,
    PlaylistReorderTracksView,
    PlaylistUpdateView,
)
from .viewsets import AlbumViewSet, ArtistViewSet, PlaylistViewSet, TrackViewSet

# Playlist views (Django templates)
urlpatterns = [
    path("playlists/", PlaylistListView.as_view(), name="playlist_list"),
    path("playlists/create/", PlaylistCreateView.as_view(), name="playlist_create"),
    path(
        "playlists/<uuid:uuid>/", PlaylistDetailView.as_view(), name="playlist_detail"
    ),
    path(
        "playlists/<uuid:uuid>/update/",
        PlaylistUpdateView.as_view(),
        name="playlist_update",
    ),
    path(
        "playlists/<uuid:uuid>/delete/",
        PlaylistDeleteView.as_view(),
        name="playlist_delete",
    ),
    path(
        "playlists/<uuid:uuid>/add-track/",
        PlaylistAddTrackView.as_view(),
        name="playlist_add_track",
    ),
    path(
        "playlists/<uuid:uuid>/remove-track/<uuid:track_uuid>/",
        PlaylistRemoveTrackView.as_view(),
        name="playlist_remove_track",
    ),
    path(
        "playlists/<uuid:uuid>/reorder/",
        PlaylistReorderTracksView.as_view(),
        name="playlist_reorder",
    ),
]


if settings.DJANGO_ADMIN_ENABLED:
    urlpatterns += [
        re_path("^$", RedirectView.as_view(url="/playlists/", permanent=True)),
        path("admin/", admin.site.urls),
    ]

if settings.DJANGO_API_ENABLED:
    api_router = DefaultRouter(trailing_slash=False)
    api_router.register("artists", ArtistViewSet)
    api_router.register("albums", AlbumViewSet)
    api_router.register("tracks", TrackViewSet)
    api_router.register("playlists", PlaylistViewSet)

    urlpatterns += [
        path("api/<version>/", include(api_router.urls)),
    ]
