import copy
class SortingError(Exception):
    pass


class SortingRoom:
    def __init__(self):
        self._state = {}
        self._state["bins"] = {}
        self._state["parcels"] = {}

    def _set_state(self, new):
        self._state = new

    def add_bin(self, name: str) -> None:
        new = copy.deepcopy(self._state)
        if name in new["bins"]:
            raise SortingError(f"Bin '{name}' already exists")
        new["bins"][name] = []
        self._set_state(new)

    def drop(self, bin_name: str, parcel: str) -> None:
        new = copy.deepcopy(self._state)
        if bin_name not in new["bins"]:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if parcel in new["parcels"]:
            raise SortingError(f"Parcel '{parcel}' is already in a bin")
        new["bins"][bin_name].append(parcel)
        new["parcels"][parcel] = bin_name
        self._set_state(new)

    def pick(self, bin_name: str) -> str:
        new = copy.deepcopy(self._state)
        if bin_name not in new["bins"]:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        if not new["bins"][bin_name]:
            raise SortingError(f"Bin '{bin_name}' is empty")
        parcel = new["bins"][bin_name].pop(0)
        del new["parcels"][parcel]
        self._set_state(new)
        return parcel

    def recall(self, parcel: str) -> str:
        new = copy.deepcopy(self._state)
        if parcel not in new["parcels"]:
            raise SortingError(f"Parcel '{parcel}' is not in any bin")
        bin_name = new["parcels"][parcel]
        new["bins"][bin_name].remove(parcel)
        del new["parcels"][parcel]
        self._set_state(new)
        return bin_name

    def empty_bin_into(self, from_bin: str, to_bin: str) -> int:
        new = copy.deepcopy(self._state)
        if from_bin not in new["bins"]:
            raise KeyError(f"Bin '{from_bin}' does not exist")
        if to_bin not in new["bins"]:
            raise KeyError(f"Bin '{to_bin}' does not exist")
        if from_bin == to_bin:
            raise ValueError(f"Cannot move parcels from and to the same bin '{from_bin}'")
        if not new["bins"][from_bin]:
            self._set_state(new)
            return 0
        parcels = new["bins"][from_bin][:]
        new["bins"][from_bin] = []
        new["bins"][to_bin].extend(parcels)
        for parcel in parcels:
            new["parcels"][parcel] = to_bin
        self._set_state(new)
        return len(parcels)

    def close_bin(self, name: str, into: str) -> int:
        new = copy.deepcopy(self._state)
        if name not in new["bins"]:
            raise KeyError(f"Bin '{name}' does not exist")
        if into not in new["bins"]:
            raise KeyError(f"Bin '{into}' does not exist")
        if name == into:
            raise ValueError(f"Cannot move parcels from and to the same bin '{name}'")
        parcels = new["bins"][name][:]
        new["bins"][name] = []
        new["bins"][into].extend(parcels)
        for parcel in parcels:
            new["parcels"][parcel] = into
        del new["bins"][name]
        self._set_state(new)
        return len(parcels)

    def get_parcels(self, bin_name: str) -> list[str]:
        if bin_name not in self._state["bins"]:
            raise KeyError(f"Bin '{bin_name}' does not exist")
        return self._state["bins"][bin_name].copy()

    def get_bins(self) -> list[str]:
        return list(self._state["bins"].keys())
