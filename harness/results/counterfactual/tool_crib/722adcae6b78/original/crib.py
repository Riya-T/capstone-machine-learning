class CribError(Exception):
    pass


class ToolCrib:
    def __init__(self):
        self.bins = {}
        self.tools = {}
        self.holders = {}

    def add_bin(self, name: str) -> None:
        if name in self.bins:
            raise CribError(f"Bin '{name}' already exists")
        self.bins[name] = []
        self.tools[name] = []

    def add_tool(self, bin_name: str, tool: str) -> None:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        if tool in self.tools[bin_name]:
            raise CribError(f"Tool '{tool}' already exists in bin '{bin_name}'")
        self.tools[bin_name].append(tool)
        self.bins[bin_name].append(tool)

    def check_out(self, tool: str, person: str) -> None:
        for bin_name, tools in self.tools.items():
            if tool in tools:
                self.tools[bin_name].remove(tool)
                self.holders[tool] = person
                return
        raise KeyError(f"Tool '{tool}' is not in any bin")

    def return_tool(self, tool: str, bin_name: str) -> None:
        if tool not in self.holders:
            raise KeyError(f"Tool '{tool}' is not checked out")
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        self.tools[bin_name].append(tool)
        del self.holders[tool]

    def return_all(self, person: str, bin_name: str) -> int:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        count = 0
        for tool in list(self.holders.keys()):
            if self.holders[tool] == person:
                self.tools[bin_name].append(tool)
                del self.holders[tool]
                count += 1
        return count

    def close_bin(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Both bins are the same")
        if name not in self.bins:
            raise KeyError(f"Bin '{name}' is not in use")
        if into not in self.bins:
            raise KeyError(f"Bin '{into}' is not in use")
        count = 0
        for tool in list(self.tools[name]):
            self.tools[into].append(tool)
            self.tools[name].remove(tool)
            count += 1
        del self.bins[name]
        return count

    def get_tools(self, bin_name: str) -> list[str]:
        if bin_name not in self.bins:
            raise KeyError(f"Bin '{bin_name}' is not in use")
        return self.tools[bin_name]

    def get_holder(self, tool: str) -> str | None:
        return self.holders.get(tool, None)
