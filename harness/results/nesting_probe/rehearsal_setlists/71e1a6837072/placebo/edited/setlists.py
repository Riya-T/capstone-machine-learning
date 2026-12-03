import copy

class SetlistError(Exception):
    pass

class Setlists:
    def __init__(self):
        self._setlists = {}
        self._setlist_order = []
        self._history = []

    def _record_state(self):
        return (copy.deepcopy(self._setlists), copy.deepcopy(self._setlist_order))

    def _restore_state(self, state):
        self._setlists, self._setlist_order = state

    def create_setlist(self, name):
        if name in self._setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        state = self._record_state()
        self._setlists[name] = []
        self._setlist_order.append(name)
        self._history.append((self.create_setlist, (name,), state))

    def add_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self._setlists[setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{setlist}'")
        state = self._record_state()
        self._setlists[setlist].append(title)
        self._history.append((self.add_song, (setlist, title), state))

    def remove_song(self, setlist, title):
        self._remove_song(setlist, title)

    def _remove_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self._setlists[setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
        state = self._record_state()
        self._setlists[setlist].remove(title)
        self._history.append((self._remove_song, (setlist, title), state))

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self._setlists:
            raise KeyError(f"Setlist '{from_setlist}' does not exist")
        if to_setlist not in self._setlists:
            raise KeyError(f"Setlist '{to_setlist}' does not exist")
        if title not in self._setlists[from_setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{from_setlist}'")
        if title in self._setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{to_setlist}'")
        state = self._record_state()
        original_from_index = self._setlists[from_setlist].index(title)
        self._setlists[from_setlist].remove(title)
        self._setlists[to_setlist].append(title)
        self._history.append((self.move_song, (title, from_setlist, to_setlist), state))

    def merge_setlists(self, source, into):
        if source not in self._setlists:
            raise KeyError(f"Setlist '{source}' does not exist")
        if into not in self._setlists:
            raise KeyError(f"Setlist '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a setlist into itself")
        state = self._record_state()
        new_songs = [title for title in self._setlists[source] if title not in self._setlists[into]]
        original_source_index = self._setlist_order.index(source)
        self._setlists[into].extend(new_songs)
        self._setlist_order.remove(source)
        del self._setlists[source]
        self._history.append((self.merge_setlists, (source, into), state))
        return len(new_songs)

    def drop_song_everywhere(self, title):
        setlists = copy.deepcopy(self._setlists)
        count = 0
        state = self._record_state()
        for setlist in setlists:
            try:
                self.remove_song(setlist, title)
                count += 1
            except KeyError:
                pass
        self._history.append((self.drop_song_everywhere, (title,), state))
        return count

    def get_songs(self, setlist):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        return copy.deepcopy(self._setlists[setlist])

    def get_setlists(self):
        return copy.deepcopy(self._setlist_order)

    def undo(self):
        if not self._history:
            raise SetlistError("Nothing to undo")
        method, args, state = self._history.pop()
        self._restore_state(state)
