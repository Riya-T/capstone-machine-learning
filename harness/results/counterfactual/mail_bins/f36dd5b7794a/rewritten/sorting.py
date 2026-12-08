class SortingError(Exception):
    pass


class SortingRoom:
    def __init__(self):
        self._bins = {}
        self._parcels = {}

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise SortingError(f"Bin '{name}' already exists.")
        self._bins[name] = []
        self._parcels[name] = []

    def drop(self, bin_name: str, parcel: str) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use.")
        if parcel in self._parcels:
            raise SortingError(f"Parcel '{parcel}' is already in a bin.")
        self._bins[bin_name].append(parcel)
        self._parcels[parcel] = bin_name

    def pick(self, bin_name: str) -> str:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use.")
        if not self._bins[bin_name]:
            raise SortingError(f"Bin '{bin_name}' is empty.")
        parcel = self._bins[bin_name].pop(0)
        del self._parcels[parcel]
        return parcel

    def recall(self, parcel: str) -> str:
        if parcel not in self._parcels:
            raise SortingError(f"Parcel '{parcel}' is not in any bin.")
        bin_name = self._parcels[parcel]
        self._bins[bin_name].remove(parcel)
        del self._parcels[parcel]
        return bin_name

    def empty_bin_into(self, from_bin: str, to_bin: str) -> int:
        if from_bin not in self._bins or to_bin not in self._bins:
            raise KeyError(f"One of the bins '{from_bin}' or '{to_bin}' is not in use.")
        if from_bin == to_bin:
            raise ValueError(f"Both bins are the same: '{from_bin}'.")
        if not self._bins[from_bin]:
            return 0
        parcels_moved = len(self._bins[from_bin])
        self._bins[to_bin].extend(self._bins[from_bin])
        self._parcels.update({parcel: to_bin for parcel in self._bins[from_bin]})
        self._bins[from_bin] = []
        return parcels_moved

    def close_bin(self, name: str, into: str) -> int:
        if name not in self._bins or into not in self._bins:
            raise KeyError(f"One of the bins '{name}' or '{into}' is not in use.")
        if name == into:
            raise ValueError(f"Both bins are the same: '{name}'.")
        parcels_moved = len(self._bins[name])
        self._bins[into].extend(self._bins[name])
        self._parcels.update({parcel: into for parcel in self._bins[name]})
        self._bins[name] = []
        del self._bins[name]
        return parcels_moved

    def get_parcels(self, bin_name: str) -> list[str]:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use.")
        return self._bins[bin_name]

    def get_bins(self) -> list[str]:
        return list(self._bins.keys())
