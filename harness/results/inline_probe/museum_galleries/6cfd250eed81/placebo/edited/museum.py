from collections import OrderedDict


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = OrderedDict()
        self._artworks = {}
        self._history = []
        self._undo_stack = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists.")
        self._galleries[name] = []
        self._record_operation("add_gallery", (name,))
        self._history.append(("add_gallery", (name,)))
        self._undo_stack.append(self._undo_add_gallery)

    def _undo_add_gallery(self, name: str):
        self._galleries.pop(name)
        self._history.pop()
        self._undo_stack.pop()

    def hang(self, artwork: str, gallery: str) -> None:
        self._hang(artwork, gallery)
        self._record_operation("hang", (artwork, gallery))
        self._history.append(("hang", (artwork, gallery)))
        self._undo_stack.append(self._undo_hang)

    def _undo_hang(self, artwork: str, gallery: str):
        self._take_down(artwork)
        self._history.pop()
        self._undo_stack.pop()

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)
        self._record_operation("take_down", (artwork,))
        self._history.append(("take_down", (artwork,)))
        self._undo_stack.append(self._undo_take_down)

    def _undo_take_down(self, artwork: str):
        self._hang(artwork, self._artworks[artwork])
        self._history.pop()
        self._undo_stack.pop()

    def _take_down(self, artwork: str):
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in any gallery.")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in any gallery.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        if self._artworks[artwork] == gallery:
            raise ValueError("Cannot move an artwork to the gallery it is already in.")
        self.take_down(artwork)
        self.hang(artwork, gallery)
        self._record_operation("move_artwork", (artwork, gallery))
        self._history.append(("move_artwork", (artwork, gallery)))
        self._undo_stack.append(self._undo_move_artwork)

    def _undo_move_artwork(self, artwork: str, gallery: str):
        previous_gallery = self._artworks[artwork]
        self.take_down(artwork)
        self.hang(artwork, previous_gallery)
        self._history.pop()
        self._undo_stack.pop()

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError("One or both of the artworks are not hanging in any gallery.")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._record_operation("swap_artworks", (first, second))
        self._history.append(("swap_artworks", (first, second)))
        self._undo_stack.append(self._undo_swap_artworks)

    def _undo_swap_artworks(self, first: str, second: str):
        self.swap_artworks(first, second)
        self._history.pop()
        self._undo_stack.pop()

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery '{name}' does not exist.")
        if into not in self._galleries:
            raise KeyError(f"Gallery '{into}' does not exist.")
        if name == into:
            raise ValueError("Cannot close a gallery into itself.")
        artworks = self._galleries.pop(name)
        self._galleries[into].extend(artworks)
        self._artworks.update({artwork: into for artwork in artworks})
        self._record_operation("close_gallery", (name, into, artworks))
        self._history.append(("close_gallery", (name, into, artworks)))
        self._undo_stack.append(self._undo_close_gallery)
        return len(artworks)

    def _undo_close_gallery(self, name: str, into: str, artworks):
        self._galleries[name] = artworks
        for artwork in artworks:
            self._artworks[artwork] = name
        self._galleries[into] = [artwork for artwork in self._galleries[into] if artwork not in artworks]
        self._history.pop()
        self._undo_stack.pop()

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        return list(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def _record_operation(self, operation: str, args: tuple):
        pass

    def undo(self) -> None:
        if not self._undo_stack:
            raise MuseumError("Nothing left to undo.")
        undo_operation = self._undo_stack.pop()
        operation, args = self._history.pop()
        undo_operation(*args)
