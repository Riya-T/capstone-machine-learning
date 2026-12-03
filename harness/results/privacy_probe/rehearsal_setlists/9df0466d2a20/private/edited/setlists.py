class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self._setlists = {}
        self._setlist_order = []
        self._undo_stack = []

    def _record_state(self):
        return (
            self._setlists.copy(),
            self._setlist_order.copy(),
        )

    def _push_undo(self, action, args, state):
        self._undo_stack.append((action, args, state))

    def create_setlist(self, name: str) -> None:
        state = self._record_state()
        try:
            if name in self._setlists:
                raise SetlistError(f"Setlist '{name}' already exists")
            self._setlists[name] = []
            self._setlist_order.append(name)
            self._push_undo("create_setlist", (name,), state)
        except Exception:
            pass

    def add_song(self, setlist: str, title: str) -> None:
        state = self._record_state()
        try:
            if setlist not in self._setlists:
                raise KeyError(f"Setlist '{setlist}' not found")
            if title in self._setlists[setlist]:
                raise SetlistError(f"Song '{title}' already in setlist '{setlist}'")
            self._setlists[setlist].append(title)
            self._push_undo("add_song", (setlist, title), state)
        except Exception:
            pass

    def remove_song(self, setlist: str, title: str) -> None:
        state = self._record_state()
        try:
            if setlist not in self._setlists:
                raise KeyError(f"Setlist '{setlist}' not found")
            if title not in self._setlists[setlist]:
                raise KeyError(f"Song '{title}' not in setlist '{setlist}'")
            index = self._setlists[setlist].index(title)
            self._setlists[setlist].remove(title)
            self._push_undo("remove_song", (setlist, title, index), state)
        except Exception:
            pass

    def move_song(self, title: str, from_setlist: str, to_setlist: str) -> None:
        state = self._record_state()
        try:
            if from_setlist not in self._setlists:
                raise KeyError(f"Setlist '{from_setlist}' not found")
            if to_setlist not in self._setlists:
                raise KeyError(f"Setlist '{to_setlist}' not found")
            if title not in self._setlists[from_setlist]:
                raise KeyError(f"Song '{title}' not in setlist '{from_setlist}'")
            if title in self._setlists[to_setlist]:
                raise SetlistError(f"Song '{title}' already in setlist '{to_setlist}'")
            index = self._setlists[from_setlist].index(title)
            self._setlists[from_setlist].remove(title)
            self._setlists[to_setlist].append(title)
            self._push_undo("move_song", (title, from_setlist, to_setlist, index), state)
        except Exception:
            pass

    def merge_setlists(self, source: str, into: str) -> int:
        state = self._record_state()
        try:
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
            self._push_undo("merge_setlists", (source, into, new_songs), state)
            return len(new_songs)
        except Exception:
            pass

    def drop_song_everywhere(self, title: str) -> int:
        state = self._record_state()
        try:
            count = 0
            for setlist in self._setlists:
                if title in self._setlists[setlist]:
                    self._setlists[setlist].remove(title)
                    count += 1
            self._push_undo("drop_song_everywhere", (title, count), state)
            return count
        except Exception:
            pass

    def get_songs(self, setlist: str) -> list[str]:
        if setlist not in self._setlists:
            raise KeyError(f"Setlist '{setlist}' not found")
        return self._setlists[setlist]

    def get_setlists(self) -> list[str]:
        return self._setlist_order

    def undo(self) -> None:
        if not self._undo_stack:
            raise SetlistError("Nothing to undo")
        action, args, state = self._undo_stack.pop()
        self._setlists, self._setlist_order = state

        if action == "create_setlist":
            name = args[0]
            del self._setlists[name]
            self._setlist_order.remove(name)
        elif action == "add_song":
            setlist, title = args
            self._setlists[setlist].remove(title)
        elif action == "remove_song":
            setlist, title, index = args
            self._setlists[setlist].insert(index, title)
        elif action == "move_song":
            title, from_setlist, to_setlist, index = args
            self._setlists[from_setlist].insert(index, title)
            self._setlists[to_setlist].remove(title)
        elif action == "merge_setlists":
            source, into, new_songs = args
            self._setlists[source] = new_songs
            self._setlists[into] = [song for song in self._setlists[into] if song not in new_songs]
            self._setlist_order.insert(self._setlist_order.index(into), source)
        elif action == "drop_song_everywhere":
            title, count = args
            for setlist in self._setlist_order[-count:]:
                if title not in self._setlists[setlist]:
                    self._setlists[setlist].append(title)
