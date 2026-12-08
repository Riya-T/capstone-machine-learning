class SortingError(Exception):
    pass


class SortingRoom:
    def __init__(self):
        self.bins = {}
        self.parcels = {}

    def add_bin(self, name: str) -> None:
        if name in self.bins:
            raise SortingError(f"Bin '{name}' already exists")
        self.bins[name] = []

    def drop(self, bin_name: str, parcel: str) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if parcel in self.parcels:
            raise SortingError(f"Parcel '{parcel}' is already in a bin")
        self.bins[bin_name].append(parcel)
        self.parcels[parcel] = bin_name

    def pick(self, bin_name: str) -> str:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if not self.bins[bin_name]:
            raise SortingError(f"Bin '{bin_name}' is empty")
        parcel = self.bins[bin_name].pop(0)
        del self.parcels[parcel]
        return parcel

    def recall(self, parcel: str) -> str:
        if parcel not in self.parcels:
            raise SortingError(f"Parcel '{parcel}' is not in any bin")
        bin_name = self.parcels[parcel]
        self.bins[bin_name].remove(parcel)
        del self.parcels[parcel]
        return bin_name

    def empty_bin_into(self, from_bin: str, to_bin: str) -> int:
        if from_bin not in self.bins:
            raise KeyError(f"Bin '{from_bin}' does not exist")
        if to_bin not in self.bins:
            raise KeyError(f"Bin '{to_bin}' does not exist")
        if from_bin == to_bin:
            raise ValueError(f"Cannot move parcels from and to the same bin '{from_bin}'")
        if not self.bins[from_bin]:
            return 0
        parcels = self.bins[from_bin][:]
        self.bins[from_bin] = []
        self.bins[to_bin].extend(parcels)
        for parcel in parcels:
            self.parcels[parcel] = to_bin
        return len(parcels)

    def close_bin(self, name: str, into: str) -> int:
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' does not exist")
        if into not in self.bins:
            raise KeyError(f"Bin '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot move parcels from and to the same bin '{name}'")
        parcels = self.bins[name][:]
        self.bins[name] = []
        self.bins[into].extend(parcels)
        for parcel in parcels:
            self.parcels[parcel] = into
        del self.bins[name]
        return len(parcels)

    def get_parcels(self, bin_name: str) -> list[str]:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self.bins[bin_name].copy()

    def get_bins(self) -> list[str]:
        return list(self.bins.keys())
