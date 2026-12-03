class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self.setlists = {}
        self.setlist_order = []
        self.history = []

    def create_setlist(self, name: str) -> None:
        if name in self.setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        self._record_state()
        self.setlists[name] = []
        self.setlist_order.append(name)

    def add_song(self, setlist: str, title: str) -> None:
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        if title in self.setlists[setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{setlist}'")
        self._record_state()
        self.setlists[setlist].append(title)

    def remove_song(self, setlist: str, title: str) -> None:
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        if title not in self.setlists[setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
        self._record_state()
        self.setlists[setlist].remove(title)

    def move_song(self, title: str, from_setlist: str, to_setlist: str) -> None:
        if from_setlist not in self.setlists:
            raise KeyError(f"Setlist '{from_setlist}' not found")
        if to_setlist not in self.setlists:
            raise KeyError(f"Setlist '{to_setlist}' not found")
        if title not in self.setlists[from_setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{from_setlist}'")
        if title in self.setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{to_setlist}'")
        self._record_state()
        from_index = self.setlists[from_setlist].index(title)
        to_index = len(self.setlists[to_setlist])
        self.setlists[to_setlist].insert(to_index, title)
        self.setlists[from_setlist].remove(title)

    def merge_setlists(self, source: str, into: str) -> int:
        if source not in self.setlists:
            raise KeyError(f"Setlist '{source}' not found")
        if into not in self.setlists:
            raise KeyError(f"Setlist '{into}' not found")
        if source == into:
            raise ValueError(f"Cannot merge setlist '{source}' into itself")
        self._record_state()
        new_songs = [song for song in self.setlists[source] if song not in self.setlists[into]]
        self.setlists[into].extend(new_songs)
        del self.setlists[source]
        self.setlist_order.remove(source)
        return len(new_songs)

    def drop_song_everywhere(self, title: str) -> int:
        self._record_state()
        count = 0
        for setlist in self.setlists:
            if title in self.setlists[setlist]:
                self.setlists[setlist].remove(title)
                count += 1
        return count

    def undo(self) -> None:
        if not self.history:
            raise SetlistError("Nothing to undo")
        state = self.history.pop()
        self.setlists = state['setlists']
        self.setlist_order = state['setlist_order']

    def _record_state(self) -> None:
        self.history.append({
            'setlists': self.setlists.copy(),
            'setlist_order': self.setlist_order.copy()
        })

    def get_songs(self, setlist: str) -> list[str]:
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        return self.setlists[setlist]

    def get_setlists(self) -> list[str]:
        return self.setlist_order
