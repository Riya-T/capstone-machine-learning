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
        if parcel in self.parcels:
            raise SortingError(f"Parcel '{parcel}' is already in a bin")
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' not found")
        self.bins[bin_name].append(parcel)
        self.parcels[parcel] = bin_name

    def pick(self, bin_name: str) -> str:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' not found")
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
            raise KeyError(f"Bin '{from_bin}' not found")
        if to_bin not in self.bins:
            raise KeyError(f"Bin '{to_bin}' not found")
        if from_bin == to_bin:
            raise ValueError(f"Cannot move parcels from and to the same bin")
        if not self.bins[from_bin]:
            return 0
        parcels = self.bins[from_bin][:]
        for parcel in parcels:
            self.bins[to_bin].append(parcel)
            self.parcels[parcel] = to_bin
        del self.bins[from_bin][:]
        return len(parcels)

    def close_bin(self, name: str, into: str) -> int:
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' not found")
        if into not in self.bins:
            raise KeyError(f"Bin '{into}' not found")
        if name == into:
            raise ValueError(f"Cannot move parcels from and to the same bin")
        parcels = self.bins[name][:]
        for parcel in parcels:
            self.bins[into].append(parcel)
            self.parcels[parcel] = into
        del self.bins[name][:]
        del self.bins[name]
        return len(parcels)

    def get_parcels(self, bin_name: str) -> list[str]:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' not found")
        return self.bins[bin_name].copy()

    def get_bins(self) -> list[str]:
        return list(self.bins.keys())
