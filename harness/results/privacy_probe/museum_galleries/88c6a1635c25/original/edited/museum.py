class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self.galleries = {}
        self.artworks = {}
        self.history = []

    def _record_operation(self, method_name, *args, **kwargs):
        # Record the current state before the operation
        state_before = {
            'galleries': {name: list(gallery) for name, gallery in self.galleries.items()},
            'artworks': dict(self.artworks)
        }
        self.history.append((method_name, args, kwargs, state_before))

    def add_gallery(self, name: str) -> None:
        if name in self.galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._record_operation('add_gallery', name)
        self.galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self.artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._record_operation('hang', artwork, gallery)
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        gallery = self.artworks.pop(artwork)
        self.galleries[gallery].remove(artwork)
        self._record_operation('take_down', artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self.artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        old_gallery = self.artworks[artwork]
        self.galleries[old_gallery].remove(artwork)
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery
        self._record_operation('move_artwork', artwork, gallery)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self.artworks or second not in self.artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging in the museum")
        old_gallery_first = self.artworks[first]
        old_gallery_second = self.artworks[second]
        index_first = self.galleries[old_gallery_first].index(first)
        index_second = self.galleries[old_gallery_second].index(second)
        self.galleries[old_gallery_first][index_first], self.galleries[old_gallery_second][index_second] = (
            self.galleries[old_gallery_second][index_second],
            self.galleries[old_gallery_first][index_first],
        )
        self.artworks[first] = old_gallery_second
        self.artworks[second] = old_gallery_first
        self._record_operation('swap_artworks', first, second)

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self.galleries or into not in self.galleries:
            raise KeyError(f"One or both galleries '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks_count = len(self.galleries[name])
        self.galleries[into].extend(self.galleries[name])
        for artwork in self.galleries[name]:
            self.artworks[artwork] = into
        del self.galleries[name]
        self._record_operation('close_gallery', name, into)
        return artworks_count

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return list(self.galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self.galleries.keys())

    def undo(self) -> None:
        if not self.history:
            raise MuseumError("Nothing to undo")
        method_name, args, kwargs, state_before = self.history.pop()
        # Restore the state before the operation
        self.galleries = {name: list(gallery) for name, gallery in state_before['galleries'].items()}
        self.artworks = dict(state_before['artworks'])
