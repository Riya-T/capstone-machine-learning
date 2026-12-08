class SortingError(Exception):
    pass


class SortingRoom:
    def __init__(self):
        self.bins = {}
        self.parcels = {}

    def add_bin(self, name: str) -> None:
        if name in self.bins:
            raise SortingError(f"Bin '{name}' already exists.")
        self.bins[name] = []
        self.parcels[name] = []

    def drop(self, bin_name: str, parcel: str) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use.")
        if parcel in self.parcels:
            raise SortingError(f"Parcel '{parcel}' is already in a bin.")
        self.bins[bin_name].append(parcel)
        self.parcels[parcel] = bin_name

    def pick(self, bin_name: str) -> str:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use.")
        if not self.bins[bin_name]:
            raise SortingError(f"Bin '{bin_name}' is empty.")
        parcel = self.bins[bin_name].pop(0)
        del self.parcels[parcel]
        return parcel

    def recall(self, parcel: str) -> str:
        if parcel not in self.parcels:
            raise SortingError(f"Parcel '{parcel}' is not in any bin.")
        bin_name = self.parcels[parcel]
        self.bins[bin_name].remove(parcel)
        del self.parcels[parcel]
        return bin_name

    def empty_bin_into(self, from_bin: str, to_bin: str) -> int:
        if from_bin not in self.bins or to_bin not in self.bins:
            raise KeyError(f"One of the bins '{from_bin}' or '{to_bin}' is not in use.")
        if from_bin == to_bin:
            raise ValueError(f"Both bins are the same: '{from_bin}'.")
        if not self.bins[from_bin]:
            return 0
        parcels_moved = len(self.bins[from_bin])
        self.bins[to_bin].extend(self.bins[from_bin])
        self.parcels.update({parcel: to_bin for parcel in self.bins[from_bin]})
        self.bins[from_bin] = []
        return parcels_moved

    def close_bin(self, name: str, into: str) -> int:
        if name not in self.bins or into not in self.bins:
            raise KeyError(f"One of the bins '{name}' or '{into}' is not in use.")
        if name == into:
            raise ValueError(f"Both bins are the same: '{name}'.")
        parcels_moved = len(self.bins[name])
        self.bins[into].extend(self.bins[name])
        self.parcels.update({parcel: into for parcel in self.bins[name]})
        self.bins[name] = []
        del self.bins[name]
        return parcels_moved

    def get_parcels(self, bin_name: str) -> list[str]:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use.")
        return self.bins[bin_name]

    def get_bins(self) -> list[str]:
        return list(self.bins.keys())
