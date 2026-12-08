class SortingError(Exception):
    pass


class SortingRoom:
    def __init__(self):
        self.bins = {}
        self.parcel_bins = {}

    def add_bin(self, name: str) -> None:
        if name in self.bins:
            raise SortingError(f"Bin '{name}' already exists")
        self.bins[name] = []

    def drop(self, bin_name: str, parcel: str) -> None:
        if parcel in self.parcel_bins:
            raise SortingError(f"Parcel '{parcel}' is already in a bin")
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        self.bins[bin_name].append(parcel)
        self.parcel_bins[parcel] = bin_name

    def pick(self, bin_name: str) -> str:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if not self.bins[bin_name]:
            raise SortingError(f"Bin '{bin_name}' is empty")
        parcel = self.bins[bin_name].pop(0)
        del self.parcel_bins[parcel]
        return parcel

    def recall(self, parcel: str) -> str:
        if parcel not in self.parcel_bins:
            raise SortingError(f"Parcel '{parcel}' is not in any bin")
        bin_name = self.parcel_bins[parcel]
        self.bins[bin_name].remove(parcel)
        del self.parcel_bins[parcel]
        return bin_name

    def empty_bin_into(self, from_bin: str, to_bin: str) -> int:
        if from_bin == to_bin:
            raise ValueError("Both bins are the same")
        if from_bin not in self.bins:
            raise KeyError(f"Bin '{from_bin}' does not exist")
        if to_bin not in self.bins:
            raise KeyError(f"Bin '{to_bin}' does not exist")
        if not self.bins[from_bin]:
            return 0
        parcels = self.bins[from_bin]
        self.bins[from_bin] = []
        self.bins[to_bin].extend(parcels)
        for parcel in parcels:
            self.parcel_bins[parcel] = to_bin
        return len(parcels)

    def close_bin(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Both bins are the same")
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' does not exist")
        if into not in self.bins:
            raise KeyError(f"Bin '{into}' does not exist")
        parcels = self.bins[name]
        self.bins[name] = []
        self.bins[into].extend(parcels)
        for parcel in parcels:
            self.parcel_bins[parcel] = into
        del self.bins[name]
        return len(parcels)

    def get_parcels(self, bin_name: str) -> list[str]:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self.bins[bin_name]

    def get_bins(self) -> list[str]:
        return list(self.bins.keys())
