"""Playlist class implementing __len__, __iter__, and __contains__."""

from typing import Iterator


class Playlist:
    """A collection of song titles."""

    def __init__(self, name: str, songs: list[str] | None = None) -> None:
        self.name = name
        self._songs: list[str] = list(songs) if songs else []

    def add_song(self, title: str) -> None:
        """Add a song title to the playlist."""
        self._songs.append(title)

    def __len__(self) -> int:
        return len(self._songs)

    def __iter__(self) -> Iterator[str]:
        return iter(self._songs)

    def __contains__(self, title: object) -> bool:
        return title in self._songs

    def __repr__(self) -> str:
        return f"Playlist(name={self.name!r}, songs={self._songs!r})"


if __name__ == "__main__":
    chill = Playlist("Chill Vibes", ["Sunset", "Ocean Waves", "Midnight Lo-Fi"])
    chill.add_song("Rainy Day")

    print(f"Playlist '{chill.name}' has {len(chill)} songs:")
    for idx, song in enumerate(chill, start=1):
        print(f"  {idx}. {song}")

    print("Is 'Sunset' in playlist?", "Sunset" in chill)
    print("Is 'Heavy Metal' in playlist?", "Heavy Metal" in chill)
