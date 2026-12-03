class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self.setlists = {}
        self.order = []

    def create_setlist(self, name):
        if name in self.setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        self.setlists[name] = []
        self.order.append(name)

    def add_song(self, setlist, title):
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self.setlists[setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{setlist}'")
        self.setlists[setlist].append(title)

    def remove_song(self, setlist, title):
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self.setlists[setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{setlist}'")
        self.setlists[setlist].remove(title)

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self.setlists:
            raise KeyError(f"Source setlist '{from_setlist}' does not exist")
        if to_setlist not in self.setlists:
            raise KeyError(f"Target setlist '{to_setlist}' does not exist")
        if title not in self.setlists[from_setlist]:
            raise KeyError(f"Song '{title}' does not exist in source setlist '{from_setlist}'")
        if title in self.setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already exists in target setlist '{to_setlist}'")
        self.setlists[from_setlist].remove(title)
        self.setlists[to_setlist].append(title)

    def merge_setlists(self, source, into):
        if source not in self.setlists:
            raise KeyError(f"Source setlist '{source}' does not exist")
        if into not in self.setlists:
            raise KeyError(f"Target setlist '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge a setlist into itself")
        new_songs = [song for song in self.setlists[source] if song not in self.setlists[into]]
        self.setlists[into].extend(new_songs)
        self.setlists.pop(source)
        self.order.remove(source)
        return len(new_songs)

    def drop_song_everywhere(self, title):
        count = 0
        for setlist in list(self.setlists.keys()):
            if title in self.setlists[setlist]:
                self.setlists[setlist].remove(title)
                count += 1
        return count

    def get_songs(self, setlist):
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        return self.setlists[setlist]

    def get_setlists(self):
        return self.order
