import copy
import functools


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._undo_stack = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery {name!r} already exists")
        self._undo_stack.append(("remove_gallery", name))
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork {artwork!r} already hangs somewhere")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        self._undo_stack.append(("take_down", artwork, gallery))
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        gallery = self._artworks.pop(artwork)
        self._undo_stack.append(("hang", artwork, gallery))
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError("Cannot move artwork to the gallery it is already in")
        old_gallery = self._artworks[artwork]
        old_index = self._galleries[old_gallery].index(artwork)
        self.take_down(artwork)
        self.hang(artwork, gallery)
        self._undo_stack.append(("move_artwork", artwork, old_gallery, old_index))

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
        self._undo_stack.append(("swap_artworks", first, second, first_gallery, second_gallery, first_index, second_index))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} does not exist")
        if name == into:
            raise ValueError("Cannot close gallery into itself")
        artworks = copy.deepcopy(self._galleries[name])
        for artwork in artworks:
            self.take_down(artwork)
            self.hang(artwork, into)
        del self._galleries[name]
        self._undo_stack.append(("reopen_gallery", name, artworks, into))
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        return self._galleries[gallery].copy()

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._undo_stack:
            raise MuseumError("Nothing to undo")
        action, *args = self._undo_stack.pop()
        try:
            if action == "remove_gallery":
                self._add_gallery(*args)
            elif action == "hang":
                self._take_down(args[0])
            elif action == "take_down":
                self._hang(*args)
            elif action == "move_artwork":
                self._move_artwork(*args)
            elif action == "swap_artworks":
                self._swap_artworks(*args)
            elif action == "reopen_gallery":
                self._reopen_gallery(*args)
        except Exception:
            self._undo_stack.append((action, *args))
            raise

    def _add_gallery(self, name: str) -> None:
        self._galleries[name] = []

    def _move_artwork(self, artwork: str, old_gallery: str, old_index: int) -> None:
        self.take_down(artwork)
        self._galleries[old_gallery].insert(old_index, artwork)
        self._artworks[artwork] = old_gallery

    def _swap_artworks(self, first: str, second: str, first_gallery: str, second_gallery: str, first_index: int, second_index: int) -> None:
        self._galleries[first_gallery][first_index], self._galleries[second_gallery][second_index] = (
            self._galleries[second_gallery][second_index],
            self._galleries[first_gallery][first_index],
        )

    def _reopen_gallery(self, name: str, artworks: list[str], into: str) -> None:
        for artwork in artworks:
            self.take_down(artwork)
            self.hang(artwork, into)
        self._galleries[name] = artworks
