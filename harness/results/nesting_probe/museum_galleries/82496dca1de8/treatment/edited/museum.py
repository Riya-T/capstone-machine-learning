import collections
import copy

class MuseumError(Exception):
    pass

class Operation:
    def undo(self, museum):
        raise NotImplementedError

class AddGalleryOperation(Operation):
    def __init__(self, name):
        self.name = name

    def undo(self, museum):
        del museum._galleries[self.name]

class HangOperation(Operation):
    def __init__(self, artwork, gallery, original_gallery, original_position):
        self.artwork = artwork
        self.gallery = gallery
        self.original_gallery = original_gallery
        self.original_position = original_position

    def undo(self, museum):
        museum._galleries[self.gallery].remove(self.artwork)
        museum._galleries[self.original_gallery].insert(self.original_position, self.artwork)
        museum._artworks[self.artwork] = self.original_gallery

class TakeDownOperation(Operation):
    def __init__(self, artwork, gallery, original_position):
        self.artwork = artwork
        self.gallery = gallery
        self.original_position = original_position

    def undo(self, museum):
        museum._galleries[self.gallery].insert(self.original_position, self.artwork)
        museum._artworks[self.artwork] = self.gallery

class MoveArtworkOperation(Operation):
    def __init__(self, artwork, original_gallery, target_gallery, original_position, target_position):
        self.artwork = artwork
        self.original_gallery = original_gallery
        self.target_gallery = target_gallery
        self.original_position = original_position
        self.target_position = target_position

    def undo(self, museum):
        museum._galleries[self.target_gallery].remove(self.artwork)
        museum._galleries[self.original_gallery].insert(self.original_position, self.artwork)
        museum._artworks[self.artwork] = self.original_gallery

class SwapArtworksOperation(Operation):
    def __init__(self, first, second, original_galleries, original_positions):
        self.first = first
        self.second = second
        self.original_galleries = original_galleries
        self.original_positions = original_positions

    def undo(self, museum):
        museum._galleries[self.original_galleries[0]][self.original_positions[0]] = self.first
        museum._galleries[self.original_galleries[1]][self.original_positions[1]] = self.second
        museum._artworks[self.first] = self.original_galleries[0]
        museum._artworks[self.second] = self.original_galleries[1]

class CloseGalleryOperation(Operation):
    def __init__(self, name, into, artworks, original_position):
        self.name = name
        self.into = into
        self.artworks = artworks
        self.original_position = original_position

    def undo(self, museum):
        for artwork in self.artworks:
            museum._galleries[self.into].remove(artwork)
            museum._galleries[self.name].append(artwork)
            museum._artworks[artwork] = self.name
        museum._galleries[self.name] = self.artworks
        keys = list(museum._galleries.keys())
        keys.insert(self.original_position, keys.pop(keys.index(self.name)))
        museum._galleries = collections.OrderedDict(zip(keys, [museum._galleries[key] for key in keys]))

class Museum:
    def __init__(self):
        self._galleries = collections.OrderedDict()
        self._artworks = {}
        self._operation_stack = []

    def add_gallery(self, name: str) -> None:
        if name in self._galleries:
            raise MuseumError(f"Gallery {name!r} already exists")
        self._galleries[name] = []
        self._operation_stack.append(AddGalleryOperation(name))

    def hang(self, artwork: str, gallery: str) -> None:
        self._hang(artwork, gallery)

    def _hang(self, artwork: str, gallery: str) -> None:
        if artwork in self._artworks:
            raise MuseumError(f"Artwork {artwork!r} already hangs in a gallery")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        original_position = len(self._galleries[gallery])
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._operation_stack.append(HangOperation(artwork, gallery, gallery, original_position))

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        gallery = self._artworks[artwork]
        original_position = self._galleries[gallery].index(artwork)
        self._galleries[gallery].remove(artwork)
        del self._artworks[artwork]
        self._operation_stack.append(TakeDownOperation(artwork, gallery, original_position))

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork {artwork!r} to the same gallery")
        original_gallery = self._artworks[artwork]
        original_position = self._galleries[original_gallery].index(artwork)
        target_position = len(self._galleries[gallery])
        self._take_down(artwork)
        self._hang(artwork, gallery)
        self._operation_stack.append(MoveArtworkOperation(artwork, original_gallery, gallery, original_position, target_position))

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"Artwork {first!r} or {second!r} is not hanging")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._operation_stack.append(SwapArtworksOperation(first, second, (gallery1, gallery2), (index1, index2)))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} does not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery {name!r} into itself")
        artworks = copy.deepcopy(self._galleries[name])
        original_position = list(self._galleries.keys()).index(name)
        for artwork in artworks:
            self._take_down(artwork)
            self._hang(artwork, into)
        del self._galleries[name]
        self._operation_stack.append(CloseGalleryOperation(name, into, artworks, original_position))
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        return copy.deepcopy(self._galleries[gallery])

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._operation_stack:
            raise MuseumError("Nothing to undo")
        operation = self._operation_stack.pop()
        operation.undo(self)
