class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging in the museum")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        old_gallery = self._artworks[artwork]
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
        self._galleries[into].extend(self._galleries[name])
        for artwork in self._galleries[name]:
            self._artworks[artwork] = into
        del self._galleries[name]
        return artworks_count

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return list(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
