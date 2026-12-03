import copy

class MuseumError(Exception):
    pass

class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._change_stack = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists.")
        self._change_stack.append(('add_gallery', self._snapshot()))
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        self._change_stack.append(('hang', self._snapshot()))
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        self._artworks[artwork] = gallery
        self._galleries[gallery].append(artwork)

    def take_down(self, artwork: str) -> None:
        self._change_stack.append(('take_down', self._snapshot()))
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork '{artwork}' to the same gallery.")
        self._change_stack.append(('move_artwork', self._snapshot()))
        original_gallery = self._artworks[artwork]
        self._take_down(artwork)
        self._hang(artwork, gallery)
        self._change_stack[-1] = ('move_artwork', self._snapshot(), original_gallery, artwork)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging.")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._change_stack.append(('swap_artworks', self._snapshot()))
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery '{name}' does not exist.")
        if into not in self._galleries:
            raise KeyError(f"Gallery '{into}' does not exist.")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself.")
        artworks = copy.deepcopy(self._galleries[name])
        self._change_stack.append(('close_gallery', self._snapshot()))
        for artwork in artworks:
            self.take_down(artwork)
            self.hang(artwork, into)
        del self._galleries[name]
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        return self._galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._change_stack:
            raise MuseumError("Nothing to undo.")
        method, snapshot, *args = self._change_stack.pop()
        if method == 'move_artwork':
            original_gallery, artwork = args
            self._restore(snapshot)
            self._take_down(artwork)
            self._hang(artwork, original_gallery)
        elif method == 'close_gallery':
            self._restore(snapshot)
            for artwork in snapshot['_galleries'][name]:
                self.take_down(artwork)
                self.hang(artwork, name)
            self._galleries[name] = snapshot['_galleries'][name]
        else:
            self._restore(snapshot)

    def _snapshot(self) -> dict:
        return {
            '_galleries': copy.deepcopy(self._galleries),
            '_artworks': copy.deepcopy(self._artworks)
        }

    def _restore(self, snapshot: dict) -> None:
        self._galleries = snapshot['_galleries']
        self._artworks = snapshot['_artworks']
