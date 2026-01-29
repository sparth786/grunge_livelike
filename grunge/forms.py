from django import forms

from .models import Playlist, Track


class PlaylistForm(forms.ModelForm):
    """Form for creating and updating playlists."""

    class Meta:
        model = Playlist
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Enter playlist name...",
                    "autofocus": True,
                }
            )
        }


class PlaylistAddTrackForm(forms.Form):
    """Form for adding a track to a playlist."""

    track = forms.ModelChoiceField(
        queryset=Track.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Select Track",
    )

    def __init__(self, *args, playlist=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.playlist = playlist
        if playlist:
            # Exclude tracks already in the playlist
            existing_track_ids = playlist.playlist_tracks.values_list(
                "track_id", flat=True
            )
            self.fields["track"].queryset = (
                Track.objects.exclude(id__in=existing_track_ids)
                .select_related("album__artist")
                .order_by("album__artist__name", "album__name", "number")
            )

            # Create better label for each track
            self.fields["track"].label_from_instance = lambda obj: (
                f"{obj.name} - {obj.album.name} ({obj.album.artist.name})"
            )


class PlaylistReorderForm(forms.Form):
    """Form for reordering tracks in a playlist."""

    order = forms.CharField(widget=forms.HiddenInput())

    def __init__(self, *args, playlist=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.playlist = playlist

    def clean_order(self):
        """Parse the order data from JSON string."""
        import json

        order_str = self.cleaned_data["order"]
        try:
            order_data = json.loads(order_str)
            # Convert to {track_id: order} format
            return {int(k): int(v) for k, v in order_data.items()}
        except (json.JSONDecodeError, ValueError):
            raise forms.ValidationError("Invalid order data")
