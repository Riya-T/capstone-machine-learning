from typing import List, Tuple, Any, Dict

class MuseumError(Exception):
    pass

class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._history = []  # Stack to keep track of operations

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._record_operation('add_gallery', (name,))
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in the museum")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._record_operation('_hang', (artwork, gallery))
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        gallery = self._artworks.pop(artwork)
        self._record_operation('_take_down', (artwork, gallery))
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        self.take_down(artwork)
        self.hang(artwork, gallery)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging in the museum")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._record_operation('swap_artworks', (first, second, gallery1, gallery2, index1, index2))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery '{name}' does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks = self._galleries.pop(name)
        self._galleries[into].extend(artworks)
        for artwork in artworks:
            self._artworks[artwork] = into
        self._record_operation('close_gallery', (name, into, artworks))
        return len(artworks)

    def get_artworks(self, gallery: str) -> List[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self._galleries[gallery].copy()

    def get_galleries(self) -> List[str]:
        return list(self._galleries.keys())

    def _record_operation(self, method: str, args: Tuple[Any, ...]) -> None:
        # Save the current state before the operation
        state = (self._galleries.copy(), self._artworks.copy())
        self._history.append((method, args, state))

    def undo(self) -> None:
        if not self._history:
            raise MuseumError("Nothing left to undo")
        method, args, state = self._history.pop()
        self._galleries, self._artworks = state
        # Call the reverse operation based on the recorded method
        if method == 'add_gallery':
            self._undo_add_gallery(args[0])
        elif method == '_hang':
            self._undo_hang(args[0], args[1])
        elif method == '_take_down':
            self._undo_take_down(args[0], args[1])
        elif method == 'swap_artworks':
            self._undo_swap_artworks(args[0], args[1], args[2], args[3], args[4], args[5])
        elif method == 'close_gallery':
            self._undo_close_gallery(args[0], args[1], args[2])

    def _undo_add_gallery(self, name: str) -> None:
        del self._galleries[name]

    def _undo_hang(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        self._take_down(artwork)

    def _undo_take_down(self, artwork: str, gallery: str) -> None:
        if artwork not in self._galleries[gallery]:
            self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def _undo_swap_artworks(self, first: str, second: str, gallery1: str, gallery2: str, index1: int, index2: int) -> None:
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = first, second

    def _undo_close_gallery(self, name: str, into: str, artworks: List[str]) -> None:
        self._galleries[name] = artworks
        for artwork in artworks:
            self._artworks[artwork] = name
        self._galleries[into] = [artwork for artwork in self._galleries[into] if artwork not in artworks]
