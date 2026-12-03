import copy
from collections import deque

class SetlistError(Exception):
    pass

class Setlists:
    def __init__(self):
        self._setlists = {}
        self._setlist_order = []
        self._history = deque()

    def _record_state(self):
        state = {
            '_setlists': copy.deepcopy(self._setlists),
            '_setlist_order': copy.deepcopy(self._setlist_order)
        }
        self._history.appendleft(state)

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
        self._record_state()
        self._remove_song(setlist, title)

    def _remove_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self._setlists[setlist]:
            raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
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
        from_index = self._setlists[from_setlist].index(title)
        self._setlists[from_setlist].remove(title)
        self._setlists[to_setlist].append(title)

    def merge_setlists(self, source, into):
        if source not in self._setlists:
            raise KeyError(f"Setlist '{source}' does not exist")
        if into not in self._setlists:
            raise KeyError(f"Setlist '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a setlist into itself")
        new_songs = [title for title in self._setlists[source] if title not in self._setlists[into]]
        self._record_state()
        self._setlists[into].extend(new_songs)
        self._setlist_order.remove(source)
        del self._setlists[source]
        return len(new_songs)

    def drop_song_everywhere(self, title):
        setlists = copy.deepcopy(self._setlists)
        count = 0
        self._record_state()
        for setlist in setlists:
            try:
                self._remove_song(setlist, title)
                count += 1
            except KeyError:
                pass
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
        state = self._history.popleft()
        self._setlists = state['_setlists']
        self._setlist_order = state['_setlist_order']
