class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self.galleries = {}
        self.artworks = {}
        self.history = []

    def add_gallery(self, name: str) -> None:
        if name in self.galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        self.galleries[name] = []
        self.history.append(('add_gallery', (name,), None))

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self.artworks:
            raise MuseumError(f"Artwork '{artwork}' already hangs in a gallery")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery
        self.history.append(('hang', (artwork, gallery), None))

    def take_down(self, artwork: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        gallery = self.artworks.pop(artwork)
        self.galleries[gallery].remove(artwork)
        self.history.append(('take_down', (artwork,), gallery))

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        if self.artworks[artwork] == gallery:
            raise ValueError(f"Artwork '{artwork}' is already in gallery '{gallery}'")
        current_gallery = self.artworks[artwork]
        current_index = self.galleries[current_gallery].index(artwork)
        self.galleries[current_gallery].remove(artwork)
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery
        self.history.append(('move_artwork', (artwork, gallery), (current_gallery, current_index)))

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self.artworks or second not in self.artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging")
        gallery1, gallery2 = self.artworks[first], self.artworks[second]
        index1 = self.galleries[gallery1].index(first)
        index2 = self.galleries[gallery2].index(second)
        self.galleries[gallery1][index1], self.galleries[gallery2][index2] = second, first
        self.artworks[first], self.artworks[second] = gallery2, gallery1
        self.history.append(('swap_artworks', (first, second), ((gallery1, index1), (gallery2, index2))))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self.galleries or into not in self.galleries:
            raise KeyError(f"One or both galleries '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself")
        artworks = self.galleries[name]
        index = self.galleries[into].index(artworks[0])
        for artwork in artworks:
            self.galleries[into].remove(artwork)
        del self.galleries[name]
        self.history.append(('close_gallery', (name, into), (artworks, index)))
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self.galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self.galleries.keys())

    def undo(self) -> None:
        if not self.history:
            raise MuseumError("Nothing to undo")
        action, args, state = self.history.pop()
        if action == 'add_gallery':
            del self.galleries[args[0]]
        elif action == 'hang':
            self.take_down(args[0])
        elif action == 'take_down':
            gallery = state
            self.galleries[gallery].append(args[0])
            self.artworks[args[0]] = gallery
        elif action == 'move_artwork':
            current_gallery, index = state
            self.galleries[current_gallery].insert(index, args[0])
            self.galleries[self.artworks[args[0]]].remove(args[0])
            self.artworks[args[0]] = current_gallery
        elif action == 'swap_artworks':
            (gallery1, index1), (gallery2, index2) = state
            self.galleries[gallery1][index1], self.galleries[gallery2][index2] = self.galleries[gallery2][index2], self.galleries[gallery1][index1]
            self.artworks[self.galleries[gallery1][index1]], self.artworks[self.galleries[gallery2][index2]] = gallery2, gallery1
        elif action == 'close_gallery':
            artworks, index = state
            self.galleries[name] = artworks
            self.galleries[into].insert(index, artworks[0])
            for artwork in artworks:
                self.artworks[artwork] = name
