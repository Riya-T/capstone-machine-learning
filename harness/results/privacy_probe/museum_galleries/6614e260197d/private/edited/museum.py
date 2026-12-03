class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._undo_stack = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._galleries[name] = []
        self._undo_stack.append(('remove_gallery', name))

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._undo_stack.append(('take_down', artwork, gallery))

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)
        self._undo_stack.append(('hang', artwork, gallery))

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        old_gallery = self._artworks[artwork]
        old_index = self._galleries[old_gallery].index(artwork)
        self._galleries[old_gallery].remove(artwork)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._undo_stack.append(('move_artwork', artwork, old_gallery, old_index))

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging")
        old_gallery_first = self._artworks[first]
        old_gallery_second = self._artworks[second]
        index_first = self._galleries[old_gallery_first].index(first)
        index_second = self._galleries[old_gallery_second].index(second)
        self._galleries[old_gallery_first][index_first], self._galleries[old_gallery_second][index_second] = (
            self._galleries[old_gallery_second][index_second],
            self._galleries[old_gallery_first][index_first],
        )
        self._artworks[first] = old_gallery_second
        self._artworks[second] = old_gallery_first
        self._undo_stack.append(('swap_artworks', first, second, old_gallery_first, old_gallery_second, index_first, index_second))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries or into not in self._galleries:
            raise KeyError(f"One or both galleries '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks = self._galleries[name]
        self._galleries[name] = []
        self._galleries[into].extend(artworks)
        for artwork in artworks:
            self._artworks[artwork] = into
        del self._galleries[name]
        self._undo_stack.append(('open_gallery', name, into, artworks))
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self._galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._undo_stack:
            raise MuseumError("Nothing to undo")
        operation = self._undo_stack.pop()
        method_name = operation[0]
        if method_name == 'remove_gallery':
            del self._galleries[operation[1]]
        elif method_name == 'hang':
            self.take_down(operation[1])
        elif method_name == 'take_down':
            self.hang(operation[1], operation[2])
        elif method_name == 'move_artwork':
            old_gallery = operation[2]
            old_index = operation[3]
            artwork = operation[1]
            self._galleries[old_gallery].insert(old_index, artwork)
            self._galleries[self._artworks[artwork]].remove(artwork)
            self._artworks[artwork] = old_gallery
        elif method_name == 'swap_artworks':
            self.swap_artworks(operation[1], operation[2])
        elif method_name == 'open_gallery':
            self._galleries[operation[1]] = operation[3]
            for artwork in operation[3]:
                self._artworks[artwork] = operation[1]
            self._galleries[operation[2]].extend(operation[3])
