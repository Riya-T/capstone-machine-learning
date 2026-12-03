class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._history = []

    def _record_operation(self, operation, *args, **kwargs):
        self._history.append((operation, args, kwargs, self._galleries.copy(), self._artworks.copy()))

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._record_operation('add_gallery', name)
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._record_operation('hang', artwork, gallery)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        gallery = self._artworks.pop(artwork)
        self._record_operation('take_down', artwork, gallery)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        old_gallery = self._artworks[artwork]
        self._record_operation('move_artwork', artwork, gallery, old_gallery=old_gallery)
        self._galleries[old_gallery].remove(artwork)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging in the museum")
        old_gallery_first = self._artworks[first]
        old_gallery_second = self._artworks[second]
        index_first = self._galleries[old_gallery_first].index(first)
        index_second = self._galleries[old_gallery_second].index(second)
        self._record_operation('swap_artworks', first, second, old_gallery_first=old_gallery_first, old_gallery_second=old_gallery_second, index_first=index_first, index_second=index_second)
        self._galleries[old_gallery_first][index_first], self._galleries[old_gallery_second][index_second] = (
            self._galleries[old_gallery_second][index_second],
            self._galleries[old_gallery_first][index_first],
        )
        self._artworks[first] = old_gallery_second
        self._artworks[second] = old_gallery_first

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries or into not in self._galleries:
            raise KeyError(f"One or both galleries '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks_count = len(self._galleries[name])
        self._record_operation('close_gallery', name, into, artworks_count=artworks_count, old_galleries=self._galleries.copy(), old_artworks=self._artworks.copy())
        self._galleries[into].extend(self._galleries[name])
        for artwork in self._galleries[name]:
            self._artworks[artwork] = into
        del self._galleries[name]
        return artworks_count

    def undo(self) -> None:
        if not self._history:
            raise MuseumError("Nothing to undo")
        operation, args, kwargs, galleries, artworks = self._history.pop()
        if operation == 'add_gallery':
            del self._galleries[args[0]]
        elif operation == 'hang':
            gallery = kwargs['gallery']
            self._galleries[gallery].remove(args[0])
            del self._artworks[args[0]]
        elif operation == 'take_down':
            gallery = kwargs['gallery']
            self._galleries[gallery].append(args[0])
            self._artworks[args[0]] = gallery
        elif operation == 'move_artwork':
            artwork, gallery = args
            old_gallery = kwargs['old_gallery']
            self._galleries[old_gallery].append(artwork)
            self._galleries[gallery].remove(artwork)
            self._artworks[artwork] = old_gallery
        elif operation == 'swap_artworks':
            first, second = args
            old_gallery_first = kwargs['old_gallery_first']
            old_gallery_second = kwargs['old_gallery_second']
            index_first = kwargs['index_first']
            index_second = kwargs['index_second']
            self._galleries[old_gallery_first][index_first], self._galleries[old_gallery_second][index_second] = (
                self._galleries[old_gallery_second][index_second],
                self._galleries[old_gallery_first][index_first],
            )
            self._artworks[first] = old_gallery_second
            self._artworks[second] = old_gallery_first
        elif operation == 'close_gallery':
            name, into = args
            artworks_count = kwargs['artworks_count']
            self._galleries[name] = self._galleries[into][-artworks_count:]
            self._galleries[into] = self._galleries[into][:-artworks_count]
            for artwork in self._galleries[name]:
                self._artworks[artwork] = name
        self._galleries = galleries
        self._artworks = artworks

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return list(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
