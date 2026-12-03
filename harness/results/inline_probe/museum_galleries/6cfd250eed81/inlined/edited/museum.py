from collections import OrderedDict
from typing import Any, Callable, List, Tuple

class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = OrderedDict()
        self._artworks = {}
        self._action_stack: List[Tuple[Callable, Tuple, Any]] = []

    def _record_action(self, method: Callable, args: Tuple, result: Any) -> None:
        self._action_stack.append((method, args, result))

    def undo(self) -> None:
        if not self._action_stack:
            raise MuseumError("Nothing to undo")
        method, args, result = self._action_stack.pop()
        method(*args)

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists.")
        self._galleries[name] = []
        self._record_action(self.remove_gallery, (name,), None)

    def remove_gallery(self, name: str) -> None:
        if name not in self._galleries:
            raise KeyError(f"Gallery '{name}' does not exist.")
        del self._galleries[name]
        self._record_action(self.add_gallery, (name,), None)

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._record_action(self.take_down, (artwork,), None)

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in any gallery.")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)
        self._record_action(self.hang, (artwork, gallery), None)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in any gallery.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        if self._artworks[artwork] == gallery:
            raise ValueError("Cannot move an artwork to the gallery it is already in.")
        gallery_take_down = self._artworks.pop(artwork)
        self._galleries[gallery_take_down].remove(artwork)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._record_action(self.move_artwork, (artwork, gallery_take_down), None)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError("One or both of the artworks are not hanging in any gallery.")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._record_action(self.swap_artworks, (second, first), None)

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
        self._record_action(self.reopen_gallery, (name, artworks, into), None)
        return len(artworks)

    def reopen_gallery(self, name: str, artworks: List[str], into: str) -> None:
        self._galleries[name] = artworks
        for artwork in artworks:
            self._artworks[artwork] = name
        self._galleries[into] = [art for art in self._galleries[into] if art not in artworks]
        self._record_action(self.close_gallery, (name, into), None)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        return list(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
