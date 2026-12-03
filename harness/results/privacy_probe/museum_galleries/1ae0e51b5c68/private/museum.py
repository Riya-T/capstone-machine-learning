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
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        current_gallery = self._artworks[artwork]
        self._galleries[current_gallery].remove(artwork)
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1 = self._galleries[gallery1].index(first)
        index2 = self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1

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
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self._galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
