import copy

class MuseumError(Exception):
    pass

class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._history = []

    def _record_state(self):
        self._history.append((copy.deepcopy(self._galleries), copy.deepcopy(self._artworks)))

    def add_gallery(self, name: str) -> None:
        self._record_state()
        if name in self._galleries:
            raise MuseumError(f"Gallery {name!r} already exists")
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        self._record_state()
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork {artwork!r} already exists")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} not found")
        self._artworks[artwork] = gallery
        self._galleries[gallery].append(artwork)

    def take_down(self, artwork: str) -> None:
        self._record_state()
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} not found")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        self._record_state()
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} not found")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} not found")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork {artwork!r} to its current gallery")
        old_gallery = self._artworks[artwork]
        self._galleries[old_gallery].remove(artwork)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def swap_artworks(self, first: str, second: str) -> None:
        self._record_state()
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both of artworks {first!r} and {second!r} not found")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1 = self._galleries[gallery1].index(first)
        index2 = self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first

    def close_gallery(self, name: str, into: str) -> int:
        self._record_state()
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} not found")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} not found")
        if name == into:
            raise ValueError(f"Cannot close gallery {name!r} into itself")
        artworks = self._galleries[name]
        self._galleries[name] = []
        for artwork in artworks:
            self._galleries[into].append(artwork)
            self._artworks[artwork] = into
        del self._galleries[name]
        return len(artworks)

    def undo(self) -> None:
        if not self._history:
            raise MuseumError("Nothing to undo")
        self._galleries, self._artworks = self._history.pop()

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} not found")
        return copy.deepcopy(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return copy.deepcopy(list(self._galleries.keys()))
