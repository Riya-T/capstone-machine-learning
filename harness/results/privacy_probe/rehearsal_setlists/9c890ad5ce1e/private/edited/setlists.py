class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self._setlists = {}
        self._order = []
        self._history = []
        self._undo_stack = []

    def _record_operation(self, method_name, args, before_state):
        self._history.append((method_name, args, before_state))

    def create_setlist(self, name):
        if name in self._setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        before_state = (self._setlists.copy(), self._order.copy())
        self._setlists[name] = []
        self._order.append(name)
        self._record_operation("create_setlist", (name,), before_state)

    def add_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self._setlists[setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{setlist}'")
        before_state = (self._setlists.copy(), self._order.copy())
        self._setlists[setlist].append(title)
        self._record_operation("add_song", (setlist, title), before_state)

    def remove_song(self, setlist, title):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self._setlists[setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{setlist}'")
        before_state = (self._setlists.copy(), self._order.copy())
        self._setlists[setlist].remove(title)
        self._record_operation("remove_song", (setlist, title), before_state)

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self._setlists:
            raise KeyError(f"Source setlist '{from_setlist}' does not exist")
        if to_setlist not in self._setlists:
            raise KeyError(f"Target setlist '{to_setlist}' does not exist")
        if title not in self._setlists[from_setlist]:
            raise KeyError(f"Song '{title}' does not exist in source setlist '{from_setlist}'")
        if title in self._setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already exists in target setlist '{to_setlist}'")
        before_state = (self._setlists.copy(), self._order.copy())
        index = self._setlists[from_setlist].index(title)
        self._setlists[from_setlist].remove(title)
        self._setlists[to_setlist].append(title)
        self._record_operation("move_song", (title, from_setlist, to_setlist), before_state)

    def merge_setlists(self, source, into):
        if source not in self._setlists:
            raise KeyError(f"Source setlist '{source}' does not exist")
        if into not in self._setlists:
            raise KeyError(f"Target setlist '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge a setlist into itself")
        before_state = (self._setlists.copy(), self._order.copy())
        new_songs = [song for song in self._setlists[source] if song not in self._setlists[into]]
        self._setlists[into].extend(new_songs)
        self._setlists.pop(source)
        self._order.remove(source)
        self._record_operation("merge_setlists", (source, into), before_state)
        return len(new_songs)

    def drop_song_everywhere(self, title):
        count = 0
        before_state = (self._setlists.copy(), self._order.copy())
        for setlist in list(self._setlists.keys()):
            if title in self._setlists[setlist]:
                self._setlists[setlist].remove(title)
                count += 1
        self._record_operation("drop_song_everywhere", (title,), before_state)
        return count

    def get_songs(self, setlist):
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        return self._setlists[setlist]

    def get_setlists(self):
        return self._order

    def undo(self):
        if not self._history:
            raise SetlistError("Nothing to undo")
        method_name, args, before_state = self._history.pop()
        self._setlists, self._order = before_state
        self._undo_stack.append((method_name, args, self._setlists.copy(), self._order.copy()))

    def redo(self):
        if not self._undo_stack:
            raise SetlistError("Nothing to redo")
        method_name, args, before_state, before_order = self._undo_stack.pop()
        self._setlists, self._order = before_state, before_order
        self._record_operation(method_name, args, before_state)
