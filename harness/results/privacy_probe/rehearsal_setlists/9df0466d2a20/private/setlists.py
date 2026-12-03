class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self._setlists = {}
        self._setlist_order = []

    def create_setlist(self, name: str) -> None:
        if name in self._setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        self._setlists[name] = []
        self._setlist_order.append(name)

    def add_song(self, setlist: str, title: str) -> None:
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        if title in self._setlists[setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{setlist}'")
        self._setlists[setlist].append(title)

    def remove_song(self, setlist: str, title: str) -> None:
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        if title not in self._setlists[setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
        self._setlists[setlist].remove(title)

    def move_song(self, title: str, from_setlist: str, to_setlist: str) -> None:
        if from_setlist not in self._setlists:
            raise KeyError(f"Setlist '{from_setlist}' not found")
        if to_setlist not in self._setlists:
            raise KeyError(f"Setlist '{to_setlist}' not found")
        if title not in self._setlists[from_setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{from_setlist}'")
        if title in self._setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{to_setlist}'")
        self._setlists[from_setlist].remove(title)
        self._setlists[to_setlist].append(title)

    def merge_setlists(self, source: str, into: str) -> int:
        if source not in self._setlists:
            raise KeyError(f"Setlist '{source}' not found")
        if into not in self._setlists:
            raise KeyError(f"Setlist '{into}' not found")
        if source == into:
            raise ValueError(f"Cannot merge setlist '{source}' into itself")
        new_songs = [song for song in self._setlists[source] if song not in self._setlists[into]]
        self._setlists[into].extend(new_songs)
        del self._setlists[source]
        self._setlist_order.remove(source)
        return len(new_songs)

    def drop_song_everywhere(self, title: str) -> int:
        count = 0
        for setlist in self._setlists:
            if title in self._setlists[setlist]:
                self._setlists[setlist].remove(title)
                count += 1
        return count

    def get_songs(self, setlist: str) -> list[str]:
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        return self._setlists[setlist]

    def get_setlists(self) -> list[str]:
        return self._setlist_order
