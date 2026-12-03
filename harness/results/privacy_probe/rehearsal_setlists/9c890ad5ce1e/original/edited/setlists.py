class SetlistError(Exception):
    pass


class Setlists:
    def __init__(self):
        self.setlists = {}
        self.order = []
        self.history = []

    def _record_operation(self, method_name, args, before_state):
        self.history.append((method_name, args, before_state))

    def create_setlist(self, name):
        if name in self.setlists:
            raise SetlistError(f"Setlist '{name}' already exists")
        before_state = (self.setlists.copy(), self.order.copy())
        self.setlists[name] = []
        self.order.append(name)
        self._record_operation('create_setlist', (name,), before_state)

    def add_song(self, setlist, title):
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title in self.setlists[setlist]:
            raise SetlistError(f"Song '{title}' already exists in setlist '{setlist}'")
        before_state = (self.setlists.copy(), self.order.copy())
        self.setlists[setlist].append(title)
        self._record_operation('add_song', (setlist, title), before_state)

    def remove_song(self, setlist, title):
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        if title not in self.setlists[setlist]:
            raise KeyError(f"Song '{title}' does not exist in setlist '{setlist}'")
        before_state = (self.setlists.copy(), self.order.copy())
        self.setlists[setlist].remove(title)
        self._record_operation('remove_song', (setlist, title), before_state)

    def move_song(self, title, from_setlist, to_setlist):
        if from_setlist not in self.setlists:
            raise KeyError(f"Source setlist '{from_setlist}' does not exist")
        if to_setlist not in self.setlists:
            raise KeyError(f"Target setlist '{to_setlist}' does not exist")
        if title not in self.setlists[from_setlist]:
            raise KeyError(f"Song '{title}' does not exist in source setlist '{from_setlist}'")
        if title in self.setlists[to_setlist]:
            raise SetlistError(f"Song '{title}' already exists in target setlist '{to_setlist}'")
        before_state = (self.setlists.copy(), self.order.copy())
        index = self.setlists[from_setlist].index(title)
        self.setlists[from_setlist].remove(title)
        self.setlists[to_setlist].append(title)
        self._record_operation('move_song', (title, from_setlist, to_setlist, index), before_state)

    def merge_setlists(self, source, into):
        if source not in self.setlists:
            raise KeyError(f"Source setlist '{source}' does not exist")
        if into not in self.setlists:
            raise KeyError(f"Target setlist '{into}' does not exist")
        if source == into:
            raise ValueError(f"Cannot merge a setlist into itself")
        before_state = (self.setlists.copy(), self.order.copy())
        new_songs = [song for song in self.setlists[source] if song not in self.setlists[into]]
        self.setlists[into].extend(new_songs)
        self.setlists.pop(source)
        self.order.remove(source)
        self._record_operation('merge_setlists', (source, into, new_songs), before_state)
        return len(new_songs)

    def drop_song_everywhere(self, title):
        count = 0
        before_state = (self.setlists.copy(), self.order.copy())
        for setlist in list(self.setlists.keys()):
            if title in self.setlists[setlist]:
                self.setlists[setlist].remove(title)
                count += 1
        self._record_operation('drop_song_everywhere', (title, count), before_state)
        return count

    def get_songs(self, setlist):
        if setlist not in self.setlists:
            raise KeyError(f"Setlist '{setlist}' does not exist")
        return self.setlists[setlist]

    def get_setlists(self):
        return self.order

    def undo(self):
        if not self.history:
            raise SetlistError("Nothing to undo")
        method_name, args, before_state = self.history.pop()
        if method_name == 'create_setlist':
            self.setlists.pop(args[0])
            self.order.remove(args[0])
        elif method_name == 'add_song':
            self.setlists[args[0]].remove(args[1])
        elif method_name == 'remove_song':
            self.setlists[args[0]].append(args[1])
        elif method_name == 'move_song':
            self.setlists[args[1]].insert(args[3], args[0])
            self.setlists[args[2]].remove(args[0])
        elif method_name == 'merge_setlists':
            self.setlists[args[0]] = args[2].copy()
            self.setlists[args[1]].extend([song for song in args[2] if song not in self.setlists[args[1]]])
            self.order.insert(self.order.index(args[1]), args[0])
        elif method_name == 'drop_song_everywhere':
            for _ in range(args[1]):
                song = args[0]
                for setlist in self.setlists:
                    if song not in self.setlists[setlist]:
                        continue
                    index = self.setlists[setlist].index(song)
                    self.setlists[setlist].insert(index, song)
                    break
