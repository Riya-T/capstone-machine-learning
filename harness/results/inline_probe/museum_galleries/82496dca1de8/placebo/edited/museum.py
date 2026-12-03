import collections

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
    def __init__(self, artwork, gallery, index):
        self.artwork = artwork
        self.gallery = gallery
        self.index = index

    def undo(self, museum):
        museum._galleries[self.gallery].remove(self.artwork)
        del museum._artworks[self.artwork]

class TakeDownOperation(Operation):
    def __init__(self, artwork, gallery, index):
        self.artwork = artwork
        self.gallery = gallery
        self.index = index

    def undo(self, museum):
        museum._galleries[self.gallery].insert(self.index, self.artwork)
        museum._artworks[self.artwork] = self.gallery

class MoveArtworkOperation(Operation):
    def __init__(self, artwork, old_gallery, old_index, new_gallery, new_index):
        self.artwork = artwork
        self.old_gallery = old_gallery
        self.old_index = old_index
        self.new_gallery = new_gallery
        self.new_index = new_index

    def undo(self, museum):
        museum._galleries[self.new_gallery].remove(self.artwork)
        museum._galleries[self.old_gallery].insert(self.old_index, self.artwork)
        museum._artworks[self.artwork] = self.old_gallery

class SwapArtworksOperation(Operation):
    def __init__(self, first, second, gallery1, gallery2, index1, index2):
        self.first = first
        self.second = second
        self.gallery1 = gallery1
        self.gallery2 = gallery2
        self.index1 = index1
        self.index2 = index2

    def undo(self, museum):
        museum._galleries[self.gallery1][self.index1], museum._galleries[self.gallery2][self.index2] = self.second, self.first
        museum._artworks[self.first], museum._artworks[self.second] = self.gallery2, self.gallery1

class CloseGalleryOperation(Operation):
    def __init__(self, name, into, artworks):
        self.name = name
        self.into = into
        self.artworks = artworks

    def undo(self, museum):
        museum._galleries[self.name] = self.artworks
        for artwork in self.artworks:
            museum._artworks[artwork] = self.name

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
        self._galleries[gallery].append(artwork)
        self._artworks[artwork] = gallery
        self._operation_stack.append(HangOperation(artwork, gallery, len(self._galleries[gallery]) - 1))

    def take_down(self, artwork: str) -> None:
        self._take_down(artwork)

    def _take_down(self, artwork: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        gallery = self._artworks[artwork]
        index = self._galleries[gallery].index(artwork)
        self._galleries[gallery].remove(artwork)
        del self._artworks[artwork]
        self._operation_stack.append(TakeDownOperation(artwork, gallery, index))

    def move_artwork(self, artwork: str, gallery: str) -> None:
        if artwork not in self._artworks:
            raise KeyError(f"Artwork {artwork!r} is not hanging")
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        if self._artworks[artwork] == gallery:
            raise ValueError(f"Cannot move artwork {artwork!r} to the same gallery")
        old_gallery = self._artworks[artwork]
        old_index = self._galleries[old_gallery].index(artwork)
        new_index = len(self._galleries[gallery])
        self.take_down(artwork)
        self.hang(artwork, gallery)
        self._operation_stack.append(MoveArtworkOperation(artwork, old_gallery, old_index, gallery, new_index))

    def swap_artworks(self, first: str, second: str) -> None:
        if first not in self._artworks or second not in self._artworks:
            raise KeyError(f"Artwork {first!r} or {second!r} is not hanging")
        gallery1, gallery2 = self._artworks[first], self._artworks[second]
        index1, index2 = self._galleries[gallery1].index(first), self._galleries[gallery2].index(second)
        self._galleries[gallery1][index1], self._galleries[gallery2][index2] = second, first
        self._artworks[first], self._artworks[second] = gallery2, gallery1
        self._operation_stack.append(SwapArtworksOperation(first, second, gallery1, gallery2, index1, index2))

    def close_gallery(self, name: str, into: str) -> int:
        if name not in self._galleries:
            raise KeyError(f"Gallery {name!r} does not exist")
        if into not in self._galleries:
            raise KeyError(f"Gallery {into!r} does not exist")
        if name == into:
            raise ValueError(f"Cannot close gallery {name!r} into itself")
        artworks = self._galleries[name].copy()
        for artwork in artworks:
            self.take_down(artwork)
            self.hang(artwork, into)
        del self._galleries[name]
        self._operation_stack.append(CloseGalleryOperation(name, into, artworks))
        return len(artworks)

    def get_artworks(self, gallery: str) -> list[str]:
        if gallery not in self._galleries:
            raise KeyError(f"Gallery {gallery!r} does not exist")
        return self._galleries[gallery].copy()

    def get_galleries(self) -> list[str]:
        return list(self._galleries.keys())

    def undo(self) -> None:
        if not self._operation_stack:
            raise MuseumError("Nothing to undo")
        operation = self._operation_stack.pop()
        operation.undo(self)
