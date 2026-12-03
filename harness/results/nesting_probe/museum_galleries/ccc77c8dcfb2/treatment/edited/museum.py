from typing import List, Tuple, Dict, Any

class MuseumError(Exception):
    pass

class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._undo_stack = []

    def _push_state(self):
        self._undo_stack.append((self._galleries.copy(), self._artworks.copy()))

    def add_gallery(self, name: str) -> None:
        self._push_state()
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        self._push_state()
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in the museum")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        self._push_state()
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        self._push_state()
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        self._take_down(artwork)
        self._hang(artwork, gallery)

    def swap_artworks(self, first: str, second: str) -> None:
        self._push_state()
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging in the museum")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first

    def close_gallery(self, name: str, into: str) -> int:
        self._push_state()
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
        return len(artworks)

    def get_artworks(self, gallery: str) -> List[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self._galleries[gallery].copy()

    def get_galleries(self) -> List[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._undo_stack:
            raise MuseumError("Nothing to undo")
        galleries_state, artworks_state = self._undo_stack.pop()
        self._galleries = galleries_state
        self._artworks = artworks_state
