class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self.setlists = {}
        self.setlist_order = []
        self.history = []
        self.future = []

    def _record_state(self):
        self.history.append({
            'setlists': self.setlists.copy(),
            'setlist_order': self.setlist_order.copy()
        })
        self.future.clear()

    def _undo_state(self, state):
        self.setlists = state['setlists']
        self.setlist_order = state['setlist_order']

    def create_setlist(self, name):
        if name in self.setlist_order:
            raise SetlistError(f"Setlist '{name}' already exists")
        self._record_state()
        self.setlists[name] = []
        self.setlist_order.append(name)

    def add_song(self, setlist, title):
        if setlist not in self.setlist_order:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self.setlists[setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{setlist}'")
        self._record_state()
        self.setlists[setlist].append(title)

    def remove_song(self, setlist, title):
        if setlist not in self.setlist_order:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self.setlists[setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{setlist}'")
        self._record_state()
        self.setlists[setlist].remove(title)

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self.setlist_order:
            raise KeyError(f"Source setlist '{from_setlist}' does not exist")
        if to_setlist not in self.setlist_order:
            raise KeyError(f"Target setlist '{to_setlist}' does not exist")
        if title not in self.setlists[from_setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{from_setlist}'")
        if title in self.setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{to_setlist}'")
        self._record_state()
        from_index = self.setlists[from_setlist].index(title)
        to_index = self.setlists[to_setlist].index(title) if title in self.setlists[to_setlist] else 0
        self.setlists[from_setlist].remove(title)
        self.setlists[to_setlist].insert(to_index, title)

    def merge_setlists(self, source, into):
        if source not in self.setlist_order:
            raise KeyError(f"Source setlist '{source}' does not exist")
        if into not in self.setlist_order:
            raise KeyError(f"Target setlist '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a setlist into itself")
        new_songs = [song for song in self.setlists[source] if song not in self.setlists[into]]
        self._record_state()
        self.setlists[into].extend(new_songs)
        self.setlists.pop(source)
        self.setlist_order.remove(source)
        return len(new_songs)

    def drop_song_everywhere(self, title):
        count = 0
        original_positions = {}
        for setlist in list(self.setlist_order):
            if title in self.setlists[setlist]:
                original_positions[setlist] = self.setlists[setlist].index(title)
                self.setlists[setlist].remove(title)
                count += 1
        self._record_state()
        for setlist, index in original_positions.items():
            self.setlists[setlist].insert(index, title)
        return count

    def get_songs(self, setlist):
        if setlist not in self.setlist_order:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        return self.setlists[setlist]

    def get_setlists(self):
        return self.setlist_order

    def undo(self):
        if not self.history:
            raise SetlistError("Nothing to undo")
        self.future.append({
            'setlists': self.setlists.copy(),
            'setlist_order': self.setlist_order.copy()
        })
        self._undo_state(self.history.pop())
