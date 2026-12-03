import collections
import copy


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = collections.OrderedDict()
        self._artworks = {}
        self._undo_stack = []

    def _push_state(self):
        # Save the current state to the undo stack
        self._undo_stack.append((copy.deepcopy(self._galleries), copy.deepcopy(self._artworks)))

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery {name!r} already exists")
        self._push_state()
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork {artwork!r} already hangs in a gallery")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        self._push_state()
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        gallery = self._artworks[artwork]
        self._push_state()
        self._galleries[gallery].remove(artwork)
        del self._artworks[artwork]

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork {artwork!r} to the same gallery")
        gallery_take_down = self._artworks[artwork]
        self._push_state()
        self._galleries[gallery_take_down].remove(artwork)
        del self._artworks[artwork]
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"Artwork {first!r} or {second!r} is not hanging")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._push_state()
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} does not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery {name!r} into itself")
        artworks = copy.deepcopy(self._galleries[name])
        self._push_state()
        for artwork in artworks:
            self._galleries[self._artworks[artwork]].remove(artwork)
            del self._artworks[artwork]
            self._galleries[into].append(artwork)
            self._artworks[artwork] = into
        del self._galleries[name]
        return len(artworks)

    def undo(self) -> None:
        if not self._undo_stack:
            raise MuseumError("Nothing to undo")
        galleries_state, artworks_state = self._undo_stack.pop()
        self._galleries = galleries_state
        self._artworks = artworks_state

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        return copy.deepcopy(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
