class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self.setlists = {}
        self.setlist_order = []

    def create_setlist(self, name: str) -> None:
        if name in self.setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        self.setlists[name] = []
        self.setlist_order.append(name)

    def add_song(self, setlist: str, title: str) -> None:
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        if title in self.setlists[setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{setlist}'")
        self.setlists[setlist].append(title)

    def remove_song(self, setlist: str, title: str) -> None:
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        if title not in self.setlists[setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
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
        self.setlists[from_setlist].remove(title)
        self.setlists[to_setlist].append(title)

    def merge_setlists(self, source: str, into: str) -> int:
        if source not in self.setlists:
            raise KeyError(f"Setlist '{source}' not found")
        if into not in self.setlists:
            raise KeyError(f"Setlist '{into}' not found")
        if source == into:
            raise ValueError(f"Cannot merge setlist '{source}' into itself")
        new_songs = [song for song in self.setlists[source] if song not in self.setlists[into]]
        self.setlists[into].extend(new_songs)
        del self.setlists[source]
        self.setlist_order.remove(source)
        return len(new_songs)

    def drop_song_everywhere(self, title: str) -> int:
        count = 0
        for setlist in self.setlists:
            if title in self.setlists[setlist]:
                self.setlists[setlist].remove(title)
                count += 1
        return count

    def get_songs(self, setlist: str) -> list[str]:
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        return self.setlists[setlist]

    def get_setlists(self) -> list[str]:
        return self.setlist_order
