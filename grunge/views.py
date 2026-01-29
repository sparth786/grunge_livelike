from django.contrib import messages
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    FormView,
    ListView,
    UpdateView,
    View,
)
from django.views.generic.detail import SingleObjectMixin

from .forms import PlaylistAddTrackForm, PlaylistForm, PlaylistReorderForm
from .models import Playlist, PlaylistTrack, Track


class PlaylistListView(ListView):
    """Display all playlists."""

    model = Playlist
    template_name = "grunge/playlist_list.html"
    context_object_name = "playlists"
    paginate_by = 10

    def get_queryset(self):
        return Playlist.objects.prefetch_related("playlist_tracks__track").all()


class PlaylistDetailView(DetailView):
    """Display a single playlist with its tracks."""

    model = Playlist
    template_name = "grunge/playlist_detail.html"
    context_object_name = "playlist"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"

    def get_queryset(self):
        return Playlist.objects.prefetch_related(
            "playlist_tracks__track__album__artist"
        )


class PlaylistCreateView(CreateView):
    """Create a new playlist."""

    model = Playlist
    form_class = PlaylistForm
    template_name = "grunge/playlist_form.html"

    def get_success_url(self):
        return reverse("playlist_detail", kwargs={"uuid": self.object.uuid})

    def form_valid(self, form):
        messages.success(
            self.request, f'Playlist "{form.instance.name}" created successfully!'
        )
        return super().form_valid(form)


class PlaylistUpdateView(UpdateView):
    """Update an existing playlist."""

    model = Playlist
    form_class = PlaylistForm
    template_name = "grunge/playlist_form.html"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"

    def get_success_url(self):
        return reverse("playlist_detail", kwargs={"uuid": self.object.uuid})

    def form_valid(self, form):
        messages.success(
            self.request, f'Playlist "{form.instance.name}" updated successfully!'
        )
        return super().form_valid(form)


class PlaylistDeleteView(DeleteView):
    """Delete a playlist."""

    model = Playlist
    template_name = "grunge/playlist_confirm_delete.html"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"
    success_url = reverse_lazy("playlist_list")

    def form_valid(self, form):
        messages.success(
            self.request, f'Playlist "{self.object.name}" deleted successfully!'
        )
        return super().form_valid(form)


class PlaylistAddTrackView(SingleObjectMixin, FormView):
    """Add a track to a playlist."""

    model = Playlist
    form_class = PlaylistAddTrackForm
    template_name = "grunge/playlist_add_track.html"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["playlist"] = self.object
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["playlist"] = self.object
        return context

    def form_valid(self, form):
        track = form.cleaned_data["track"]
        playlist = self.object

        # Get the next order number
        max_order = playlist.playlist_tracks.aggregate(Max("order"))["order__max"]
        next_order = (max_order or 0) + 1

        PlaylistTrack.objects.create(playlist=playlist, track=track, order=next_order)
        messages.success(self.request, f'Track "{track.name}" added to playlist!')
        return redirect("playlist_detail", uuid=playlist.uuid)


class PlaylistRemoveTrackView(View):
    """Remove a track from a playlist."""

    def post(self, request, uuid, track_uuid):
        playlist = get_object_or_404(Playlist, uuid=uuid)
        track = get_object_or_404(Track, uuid=track_uuid)

        playlist_track = get_object_or_404(
            PlaylistTrack, playlist=playlist, track=track
        )
        track_name = track.name
        playlist_track.delete()

        # Reorder remaining tracks
        with transaction.atomic():
            for i, pt in enumerate(playlist.playlist_tracks.all(), start=1):
                if pt.order != i:
                    pt.order = i
                    pt.save(update_fields=["order"])

        messages.success(request, f'Track "{track_name}" removed from playlist!')
        return redirect("playlist_detail", uuid=uuid)


class PlaylistReorderTracksView(SingleObjectMixin, FormView):
    """Reorder tracks in a playlist."""

    model = Playlist
    form_class = PlaylistReorderForm
    template_name = "grunge/playlist_reorder.html"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().post(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["playlist"] = self.object
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["playlist"] = self.object
        context["playlist_tracks"] = self.object.playlist_tracks.select_related(
            "track__album__artist"
        )
        return context

    def form_valid(self, form):
        order_data = form.cleaned_data["order"]
        playlist = self.object

        with transaction.atomic():
            for track_id, new_order in order_data.items():
                PlaylistTrack.objects.filter(
                    playlist=playlist, track_id=track_id
                ).update(order=new_order)

        messages.success(self.request, "Tracks reordered successfully!")
        return redirect("playlist_detail", uuid=playlist.uuid)
