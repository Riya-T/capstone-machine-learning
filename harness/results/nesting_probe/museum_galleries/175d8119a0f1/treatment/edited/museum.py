import copy


class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self._galleries = {}
        self._artworks = {}
        self._history = []

    def _record_state(self):
        return (copy.deepcopy(self._galleries), copy.deepcopy(self._artworks))

    def _apply_state(self, galleries, artworks):
        self._galleries = galleries
        self._artworks = artworks

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery '{name}' already exists.")
        state = self._record_state()
        self._galleries[name] = []
        self._history.append(('add_gallery', (name,), state))

    def hang(self, artwork: str, gallery: str) -> None:
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        state = self._record_state()
        self._artworks[artwork] = gallery
        self._galleries[gallery].append(artwork)
        self._history.append(('_hang', (artwork, gallery), state))

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        state = self._record_state()
        gallery = self._artworks.pop(artwork)
        self._galleries[gallery].remove(artwork)
        self._history.append(('_take_down', (artwork,), state))

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging.")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork '{artwork}' to the same gallery.")
        state = self._record_state()
        self._take_down(artwork)
        self._hang(artwork, gallery)
        self._history.append(('move_artwork', (artwork, gallery), state))

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"One or both artworks '{first}' and '{second}' are not hanging.")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        state = self._record_state()
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._history.append(('swap_artworks', (first, second), state))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery '{name}' does not exist.")
        if into not in self._galleries:
            raise KeyError(f"Gallery '{into}' does not exist.")
        if name == into:
            raise ValueError(f"Cannot close gallery '{name}' into itself.")
        artworks = copy.deepcopy(self._galleries[name])
        state = self._record_state()
        for artwork in artworks:
            self._take_down(artwork)
            self._hang(artwork, into)
        del self._galleries[name]
        self._history.append(('close_gallery', (name, into), state))
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist.")
        return self._galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._history:
            raise MuseumError("Nothing left to undo.")
        method, args, state = self._history.pop()
        self._apply_state(*state)
