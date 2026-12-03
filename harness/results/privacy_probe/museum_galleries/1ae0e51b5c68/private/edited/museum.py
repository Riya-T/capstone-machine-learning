class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._history = []

    def _record_operation(self, method_name, *args):
        self._history.append((method_name, args))

    def _clear_history(self):
        self._history = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._galleries[name] = []
        self._record_operation("add_gallery", name)

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._record_operation("hang", artwork, gallery)

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)
        self._record_operation("take_down", artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        current_gallery = self._artworks[artwork]
        current_index = self._galleries[current_gallery].index(artwork)
        new_index = len(self._galleries[gallery])
        self._galleries[current_gallery].remove(artwork)
        self._galleries[gallery].insert(new_index, artwork)
        self._artworks[artwork] = gallery
        self._record_operation("move_artwork", artwork, current_gallery, current_index, new_index)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1 = self._galleries[gallery1].index(first)
        index2 = self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._record_operation("swap_artworks", first, second, gallery1, gallery2, index1, index2)

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries or into not in self._galleries:
            raise KeyError(f"One or both galleries '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks = self._galleries[name]
        for artwork in artworks:
            self._galleries[into].append(artwork)
            self._artworks[artwork] = into
        del self._galleries[name]
        self._record_operation("close_gallery", name, into, artworks)
        return len(artworks)

    def undo(self) -> None:
        if not self._history:
            raise MuseumError("Nothing to undo")
        method_name, args = self._history.pop()
        if method_name == "add_gallery":
            self._remove_gallery(args[0])
        elif method_name == "hang":
            self._take_down(args[0])
        elif method_name == "take_down":
            self._hang(args[0], self._artworks[args[0]])
        elif method_name == "move_artwork":
            self._move_artwork(args[0], args[1], args[2], args[3])
        elif method_name == "swap_artworks":
            self._swap_artworks(args[0], args[1], args[2], args[3], args[4], args[5])
        elif method_name == "close_gallery":
            self._reopen_gallery(args[0], args[1], args[2])

    def _remove_gallery(self, name: str) -> None:
        del self._galleries[name]

    def _take_down(self, artwork: str) -> None:
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def _hang(self, artwork: str, gallery: str) -> None:
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def _move_artwork(self, artwork: str, from_gallery: str, from_index: int, to_index: int) -> None:
        artwork_to_move = self._galleries[from_gallery].pop(from_index)
        self._galleries[from_gallery].insert(to_index, artwork_to_move)
        self._artworks[artwork] = from_gallery

    def _swap_artworks(self, first: str, second: str, gallery1: str, gallery2: str, index1: int, index2: int) -> None:
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1

    def _reopen_gallery(self, name: str, into: str, artworks: list[str]) -> None:
        self._galleries[name] = []
        for artwork in artworks:
            self._galleries[name].append(artwork)
            self._artworks[artwork] = name

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self._galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
