class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self.galleries = {}
        self.artworks = {}

    def add_gallery(self, name: str) -> None:
        if name in self.galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self.galleries[name] = []

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self.artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery

    def take_down(self, artwork: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        gallery = self.artworks.pop(artwork)
        self.galleries[gallery].remove(artwork)

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self.artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        old_gallery = self.artworks[artwork]
        self.galleries[old_gallery].remove(artwork)
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self.artworks or second not in self.artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging")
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

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self.galleries or into not in self.galleries:
            raise KeyError(f"One or both galleries '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks = self.galleries[name]
        self.galleries[name] = []
        self.galleries[into].extend(artworks)
        for artwork in artworks:
            self.artworks[artwork] = into
        del self.galleries[name]
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self.galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self.galleries.keys())
