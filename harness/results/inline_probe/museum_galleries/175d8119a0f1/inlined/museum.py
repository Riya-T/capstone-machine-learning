import copy


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists.")
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        self._artworks[artwork] = gallery
        self._galleries[gallery].append(artwork)

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork '{artwork}' to the same gallery.")
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        gallery_take_down = self._artworks.pop(artwork)
        self._galleries[gallery_take_down].remove(artwork)
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        self._artworks[artwork] = gallery
        self._galleries[gallery].append(artwork)

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging.")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery '{name}' does not exist.")
        if into not in self._galleries:
            raise KeyError(f"Gallery '{into}' does not exist.")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself.")
        artworks = copy.deepcopy(self._galleries[name])
        for artwork in artworks:
            if artwork not in self._artworks:
                raise KeyError(f"Artwork '{artwork}' is not hanging.")
            gallery = self._artworks.pop(artwork)
            self._galleries[gallery].remove(artwork)
            if artwork in self._artworks:
                raise MuseumError(f"Artwork '{artwork}' already exists.")
            if into not in self._galleries:
                raise KeyError(f"Gallery '{into}' does not exist.")
            self._artworks[artwork] = into
            self._galleries[into].append(artwork)
        del self._galleries[name]
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        return self._galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
