import copy


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery {name!r} already exists")
        self._galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork {artwork!r} already hangs somewhere")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError("Cannot move artwork to the gallery it is already in")
        if artwork not in self._artworks:
            raise KeyError(f'Artwork {artwork!r} is not hanging')
        gallery_take_down = self._artworks.pop(artwork)
        self._galleries[gallery_take_down].remove(artwork)
        if artwork in self._artworks:
            raise MuseumError(f'Artwork {artwork!r} already hangs somewhere')
        if gallery not in self._galleries:
            raise KeyError(f'Gallery {gallery!r} does not exist')
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery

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

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} does not exist")
        if name == into:
            raise ValueError("Cannot close gallery into itself")
        artworks = copy.deepcopy(self._galleries[name])
        for artwork in artworks:
            if artwork not in self._artworks:
                raise KeyError(f'Artwork {artwork!r} is not hanging')
            gallery = self._artworks.pop(artwork)
            self._galleries[gallery].remove(artwork)
            if artwork in self._artworks:
                raise MuseumError(f'Artwork {artwork!r} already hangs somewhere')
            if into not in self._galleries:
                raise KeyError(f'Gallery {into!r} does not exist')
            self._galleries[into].append(artwork)
            self._artworks[artwork] = into
        del self._galleries[name]
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        return self._galleries[gallery].copy()

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())
