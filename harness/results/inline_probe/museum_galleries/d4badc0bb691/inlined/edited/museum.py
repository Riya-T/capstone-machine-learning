import copy
import collections


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._undo_stack = collections.deque()

    def _record_change(self, action, *args, **kwargs):
        self._undo_stack.append((action, args, kwargs))

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery {name!r} already exists")
        self._record_change("add_gallery", name)
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork {artwork!r} already hangs somewhere")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        self._record_change("hang", artwork, gallery)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)
        self._record_change("take_down", artwork, gallery)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError("Cannot move artwork to the gallery it is already in")
        gallery_take_down = self._artworks[artwork]
        old_index = self._galleries[gallery_take_down].index(artwork)
        self._galleries[gallery_take_down].remove(artwork)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._record_change("move_artwork", artwork, gallery, gallery_take_down, old_index)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError("One or both artworks are not hanging")
        first_gallery = self._artworks[first]
        second_gallery = self._artworks[second]
        first_index = self._galleries[first_gallery].index(first)
        second_index = self._galleries[second_gallery].index(second)
        self._galleries[first_gallery][first_index], self._galleries[second_gallery][second_index] = (
            self._galleries[second_gallery][second_index],
            self._galleries[first_gallery][first_index],
        )
        self._record_change("swap_artworks", first, second, first_gallery, second_gallery, first_index, second_index)

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} does not exist")
        if name == into:
            raise ValueError("Cannot close gallery into itself")
        artworks = copy.deepcopy(self._galleries[name])
        for artwork in artworks:
            gallery = self._artworks.pop(artwork)
            self._galleries[gallery].remove(artwork)
            self._galleries[into].append(artwork)
            self._artworks[artwork] = into
        del self._galleries[name]
        self._record_change("close_gallery", name, into, artworks)
        return len(artworks)

    def undo(self) -> None:
        if not self._undo_stack:
            raise MuseumError("Nothing to undo")
        action, args, kwargs = self._undo_stack.pop()
        if action == "add_gallery":
            self._undo_add_gallery(*args)
        elif action == "hang":
            self._undo_hang(*args, **kwargs)
        elif action == "take_down":
            self._undo_take_down(*args, **kwargs)
        elif action == "move_artwork":
            self._undo_move_artwork(*args, **kwargs)
        elif action == "swap_artworks":
            self._undo_swap_artworks(*args, **kwargs)
        elif action == "close_gallery":
            self._undo_close_gallery(*args, **kwargs)

    def _undo_add_gallery(self, name: str) -> None:
        del self._galleries[name]

    def _undo_hang(self, artwork: str, gallery: str) -> None:
        self._galleries[gallery].remove(artwork)
        self._artworks[artwork] = gallery

    def _undo_take_down(self, artwork: str, gallery: str) -> None:
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def _undo_move_artwork(self, artwork: str, gallery: str, gallery_take_down: str, old_index: int) -> None:
        self._galleries[gallery].remove(artwork)
        self._galleries[gallery_take_down].insert(old_index, artwork)
        self._artworks[artwork] = gallery_take_down

    def _undo_swap_artworks(self, first: str, second: str, first_gallery: str, second_gallery: str, first_index: int, second_index: int) -> None:
        self._galleries[first_gallery][first_index], self._galleries[second_gallery][second_index] = (
            self._galleries[second_gallery][second_index],
            self._galleries[first_gallery][first_index],
        )

    def _undo_close_gallery(self, name: str, into: str, artworks: list[str]) -> None:
        self._galleries[name] = []
        for artwork in artworks:
            self._galleries[into].remove(artwork)
            self._galleries[name].append(artwork)
            self._artworks[artwork] = name

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        return self._galleries[gallery].copy()

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
