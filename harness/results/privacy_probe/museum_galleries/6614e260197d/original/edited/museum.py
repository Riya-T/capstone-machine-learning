from copy import deepcopy

class MuseumError(Exception):
    pass


class Museum:
    def __init__(self):
        self.galleries = {}
        self.artworks = {}
        self._history = []

    def _record_state(self):
        state = {
            'galleries': deepcopy(self.galleries),
            'artworks': deepcopy(self.artworks)
        }
        return state

    def _restore_state(self, state):
        self.galleries = deepcopy(state['galleries'])
        self.artworks = deepcopy(state['artworks'])

    def _add_to_history(self, method, args, state):
        self._history.append((method, args, state))

    def add_gallery(self, name: str) -> None:
        if name in self.galleries:
            raise MuseumError(f"Gallery '{name}' already exists")
        state = self._record_state()
        self.galleries[name] = []
        self._add_to_history('add_gallery', (name,), state)

    def hang(self, artwork: str, gallery: str) -> None:
        if artwork in self.artworks:
            raise MuseumError(f"Artwork '{artwork}' already exists")
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        state = self._record_state()
        self.galleries[gallery].append(artwork)
        self.artworks[artwork] = gallery
        self._add_to_history('hang', (artwork, gallery), state)

    def take_down(self, artwork: str) -> None:
        if artwork not in self.artworks:
            raise KeyError(f"Artwork '{artwork}' is not hanging")
        gallery = self.artworks.pop(artwork)
        self.galleries[gallery].remove(artwork)
        state = self._record_state()
        self._add_to_history('take_down', (artwork,), state)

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
        state = self._record_state()
        self._add_to_history('move_artwork', (artwork, gallery), state)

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
        state = self._record_state()
        self._add_to_history('swap_artworks', (first, second), state)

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
        state = self._record_state()
        self._add_to_history('close_gallery', (name, into), state)
        return len(artworks)

    def undo(self) -> None:
        if not self._history:
            raise MuseumError("Nothing left to undo")
        method, args, state = self._history.pop()
        self._restore_state(state)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self.galleries:
            raise KeyError(f"Gallery '{gallery}' does not exist")
        return self.galleries[gallery]

    def get_galleries(self) -> list[str]:
        return list(self.galleries.keys())
