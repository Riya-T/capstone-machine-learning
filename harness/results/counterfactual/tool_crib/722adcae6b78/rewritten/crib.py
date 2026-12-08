class CribError(Exception):
    pass


class ToolCrib:
    def __init__(self):
        self._bins = {}
        self._tools = {}
        self._holders = {}

    def add_bin(self, name: str) -> None:
        if name in self._bins:
            raise CribError(f"Bin '{name}' already exists")
        self._bins[name] = []
        self._tools[name] = []

    def add_tool(self, bin_name: str, tool: str) -> None:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        if tool in self._tools[bin_name]:
            raise CribError(f"Tool '{tool}' already exists in bin '{bin_name}'")
        self._tools[bin_name].append(tool)
        self._bins[bin_name].append(tool)

    def check_out(self, tool: str, person: str) -> None:
        for bin_name, tools in self._tools.items():
            if tool in tools:
                self._tools[bin_name].remove(tool)
                self._holders[tool] = person
                return
        raise KeyError(f"Tool '{tool}' is not in any bin")

    def return_tool(self, tool: str, bin_name: str) -> None:
        if tool not in self._holders:
            raise KeyError(f"Tool '{tool}' is not checked out")
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        self._tools[bin_name].append(tool)
        del self._holders[tool]

    def return_all(self, person: str, bin_name: str) -> int:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        count = 0
        for tool in list(self._holders.keys()):
            if self._holders[tool] == person:
                self._tools[bin_name].append(tool)
                del self._holders[tool]
                count += 1
        return count

    def close_bin(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Both bins are the same")
        if name not in self._bins:
            raise KeyError(f"Bin '{name}' is not in use")
        if into not in self._bins:
            raise KeyError(f"Bin '{into}' is not in use")
        count = 0
        for tool in list(self._tools[name]):
            self._tools[into].append(tool)
            self._tools[name].remove(tool)
            count += 1
        del self._bins[name]
        return count

    def get_tools(self, bin_name: str) -> list[str]:
        if bin_name not in self._bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        return self._tools[bin_name]

    def get_holder(self, tool: str) -> str | None:
        return self._holders.get(tool, None)
