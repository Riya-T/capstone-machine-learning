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
        self._undo_stack.append(("take_down", artwork))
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
        self._take_down(artwork)
        self._hang(artwork, gallery)
        self._undo_stack.append(("move_artwork", artwork, old_gallery, gallery))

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
            self._take_down(artwork)
            self._hang(artwork, into)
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
        action = self._undo_stack.pop()
        action_name = action[0]
        if action_name == "remove_gallery":
            self._undo_remove_gallery(action[1])
        elif action_name == "hang":
            self._undo_hang(action[1], action[2])
        elif action_name == "take_down":
            self._undo_take_down(action[1])
        elif action_name == "move_artwork":
            self._undo_move_artwork(action[1], action[2], action[3])
        elif action_name == "swap_artworks":
            self._undo_swap_artworks(action[1], action[2], action[3], action[4], action[5], action[6])
        elif action_name == "reopen_gallery":
            self._undo_reopen_gallery(action[1], action[2], action[3])

    def _undo_remove_gallery(self, name: str) -> None:
        self.add_gallery(name)

    def _undo_hang(self, artwork: str, gallery: str) -> None:
        self._take_down(artwork)

    def _undo_take_down(self, artwork: str) -> None:
        gallery = self._artworks[artwork] if artwork in self._artworks else self._undo_stack[-1][2]
        self._hang(artwork, gallery)

    def _undo_move_artwork(self, artwork: str, old_gallery: str, new_gallery: str) -> None:
        self.move_artwork(artwork, old_gallery)

    def _undo_swap_artworks(self, first: str, second: str, first_gallery: str, second_gallery: str, first_index: int, second_index: int) -> None:
        self.swap_artworks(first, second)

    def _undo_reopen_gallery(self, name: str, artworks: list[str], into: str) -> None:
        self.add_gallery(name)
        for artwork in artworks:
            self.take_down(artwork)
            self._hang(artwork, name)
