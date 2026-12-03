import copy

class SetlistError(Exception):
    pass

class Setlists:
    def __init__(self):
        self._setlists = {}
        self._setlist_order = []
        self._history = []
        self._last_successful_state = None

    def _record_state(self):
        current_state = (copy.deepcopy(self._setlists), copy.deepcopy(self._setlist_order))
        if self._last_successful_state is not None:
            self._history.append(self._last_successful_state)
        self._last_successful_state = current_state

    def _restore_state(self, state):
        self._setlists, self._setlist_order = state

    def create_setlist(self, name):
        if name in self._setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        self._record_state()
        self._setlists[name] = []
        self._setlist_order.append(name)

    def add_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self._setlists[setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{setlist}'")
        self._record_state()
        self._setlists[setlist].append(title)

    def remove_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self._setlists[setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
        self._record_state()
        self._setlists[setlist].remove(title)

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self._setlists:
            raise KeyError(f"Setlist '{from_setlist}' does not exist")
        if to_setlist not in self._setlists:
            raise KeyError(f"Setlist '{to_setlist}' does not exist")
        if title not in self._setlists[from_setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{from_setlist}'")
        if title in self._setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already in setlist '{to_setlist}'")
        self._record_state()
        index = self._setlists[from_setlist].index(title)
        self._setlists[from_setlist].remove(title)
        self._setlists[to_setlist].insert(index, title)

    def merge_setlists(self, source, into):
        if source not in self._setlists:
            raise KeyError(f"Setlist '{source}' does not exist")
        if into not in self._setlists:
            raise KeyError(f"Setlist '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a setlist into itself")
        self._record_state()
        new_songs = [title for title in self._setlists[source] if title not in self._setlists[into]]
        self._setlists[into].extend(new_songs)
        self._setlist_order.remove(source)
        del self._setlists[source]
        return len(new_songs)

    def drop_song_everywhere(self, title):
        setlists = copy.deepcopy(self._setlists)
        count = 0
        for setlist in setlists:
            try:
                if setlist not in self._setlists:
                    raise KeyError(f"Setlist '{setlist}' does not exist")
                if title not in self._setlists[setlist]:
                    raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
                self._setlists[setlist].remove(title)
                count += 1
            except KeyError:
                pass
        self._record_state()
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
        self._restore_state(self._history.pop())
        self._last_successful_state = self._history[-1] if self._history else None
