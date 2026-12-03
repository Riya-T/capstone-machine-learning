class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self._setlists = {}
        self._setlist_order = []
        self._history = []

    def _record_state(self):
        return {
            '_setlists': self._setlists.copy(),
            '_setlist_order': self._setlist_order.copy()
        }

    def _undo_state(self, state):
        self._setlists = state['_setlists'].copy()
        self._setlist_order = state['_setlist_order'].copy()

    def create_setlist(self, name):
        if name in self._setlist_order:
            raise SetlistError(f"Setlist '{name}' already exists")
        state = self._record_state()
        self._setlists[name] = []
        self._setlist_order.append(name)
        self._history.append(('create_setlist', state, (name,), {}))

    def add_song(self, setlist, title):
        if setlist not in self._setlist_order:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self._setlists[setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{setlist}'")
        state = self._record_state()
        self._setlists[setlist].append(title)
        self._history.append(('add_song', state, (setlist, title,), {}))

    def remove_song(self, setlist, title):
        if setlist not in self._setlist_order:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self._setlists[setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{setlist}'")
        state = self._record_state()
        old_position = self._setlists[setlist].index(title)
        self._setlists[setlist].remove(title)
        self._history.append(('remove_song', state, (setlist, title,), {'old_position': old_position}))

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self._setlist_order:
            raise KeyError(f"Source setlist '{from_setlist}' does not exist")
        if to_setlist not in self._setlist_order:
            raise KeyError(f"Target setlist '{to_setlist}' does not exist")
        if title not in self._setlists[from_setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{from_setlist}'")
        if title in self._setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{to_setlist}'")
        state = self._record_state()
        old_position = self._setlists[from_setlist].index(title)
        self._setlists[from_setlist].remove(title)
        self._setlists[to_setlist].append(title)
        self._history.append(('move_song', state, (title, from_setlist, to_setlist,), {'old_position': old_position}))

    def merge_setlists(self, source, into):
        if source not in self._setlist_order:
            raise KeyError(f"Source setlist '{source}' does not exist")
        if into not in self._setlist_order:
            raise KeyError(f"Target setlist '{into}' does not exist")
        if source == into:
            raise ValueError("Cannot merge a setlist into itself")
        state = self._record_state()
        new_songs = [song for song in self._setlists[source] if song not in self._setlists[into]]
        self._setlists[into].extend(new_songs)
        self._setlists.pop(source)
        self._setlist_order.remove(source)
        self._history.append(('merge_setlists', state, (source, into,), {'new_songs': new_songs}))
        return len(new_songs)

    def drop_song_everywhere(self, title):
        state = self._record_state()
        count = 0
        old_positions = {}
        for setlist in list(self._setlist_order):
            if title in self._setlists[setlist]:
                old_position = self._setlists[setlist].index(title)
                self._setlists[setlist].remove(title)
                old_positions[setlist] = old_position
                count += 1
        self._history.append(('drop_song_everywhere', state, (title,), {'count': count, 'old_positions': old_positions}))
        return count

    def get_songs(self, setlist):
        if setlist not in self._setlist_order:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        return self._setlists[setlist]

    def get_setlists(self):
        return self._setlist_order

    def undo(self):
        if not self._history:
            raise SetlistError("Nothing to undo")
        method, state, args, kwargs = self._history.pop()
        if method == 'create_setlist':
            self._undo_state(state)
        elif method == 'add_song':
            self._undo_state(state)
            self._setlists[args[0]].pop()
        elif method == 'remove_song':
            self._undo_state(state)
            self._setlists[args[0]].insert(kwargs['old_position'], args[1])
        elif method == 'move_song':
            self._undo_state(state)
            self._setlists[args[2]].remove(args[0])
            self._setlists[args[1]].insert(kwargs['old_position'], args[0])
        elif method == 'merge_setlists':
            self._undo_state(state)
            self._setlists[args[0]] = kwargs['new_songs']
            self._setlist_order.insert(args[1], args[0])
        elif method == 'drop_song_everywhere':
            self._undo_state(state)
            for setlist in self._setlist_order:
                if setlist in kwargs['old_positions']:
                    self._setlists[setlist].insert(kwargs['old_positions'][setlist], args[0])
