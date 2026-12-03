from collections import OrderedDict


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = OrderedDict()
        self._artworks = {}
        self._operations = []
        self._undo_operations = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists.")
        self._operations.append(('add_gallery', (name,), self._undo_add_gallery))
        self._galleries[name] = []

    def _undo_add_gallery(self, name):
        del self._galleries[name]

    def hang(self, artwork: str, gallery: str) -> None:
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        self._operations.append(('hang', (artwork, gallery,), self._undo_hang))
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def _undo_hang(self, artwork, gallery):
        self._take_down(artwork)

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in any gallery.")
        gallery = self._artworks.pop(artwork)
        self._operations.append(('take_down', (artwork,), self._undo_take_down))
        self._galleries[gallery].remove(artwork)

    def _undo_take_down(self, artwork):
        self._hang(artwork, self._artworks[artwork])

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in any gallery.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        if self._artworks[artwork] == gallery:
            raise ValueError("Cannot move an artwork to the gallery it is already in.")
        old_gallery = self._artworks[artwork]
        self._take_down(artwork)
        self._hang(artwork, gallery)
        self._operations.append(('move_artwork', (artwork, gallery,), self._undo_move_artwork, old_gallery))

    def _undo_move_artwork(self, artwork, gallery, old_gallery):
        self._take_down(artwork)
        self._hang(artwork, old_gallery)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError("One or both of the artworks are not hanging in any gallery.")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._operations.append(('swap_artworks', (first, second,), self._undo_swap_artworks, gallery1, gallery2, index1, index2))

    def _undo_swap_artworks(self, first, second, gallery1, gallery2, index1, index2):
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = first, second
        self._artworks[first], self._artworks[second] = gallery1, gallery2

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
        self._operations.append(('close_gallery', (name, into,), self._undo_close_gallery, artworks))
        return len(artworks)

    def _undo_close_gallery(self, name, into, artworks):
        self._galleries[name] = artworks
        for artwork in artworks:
            self._artworks[artwork] = name
        self._galleries[into] = [artwork for artwork in self._galleries[into] if artwork not in artworks]

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        return list(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._operations:
            raise MuseumError("Nothing left to undo.")
        operation, args, undo_func, *extra_args = self._operations.pop()
        undo_func(*args, *extra_args)
        self._undo_operations.append((operation, args, undo_func, *extra_args))
