Write the class in a way that allows for a consistent state before and after any operation. This can be achieved by maintaining an order of elements and tracking the state before any operation. This will make it easier to implement transactional approaches where multiple operations can be attempted and rolled back if any part of the operation fails.

```python
# file: inventory.py
class InventoryError(Exception):
    pass


class NotEnoughItems(InventoryError):
    pass


class Inventory:
    def __init__(self):
        self.shelves = {}
        self.shelf_order = []

    def add_shelf(self, name: str) -> None:
        if name in self.shelves:
            raise InventoryError(f"Shelf '{name}' already exists")
        self.shelves[name] = {}
        self.shelf_order.append(name)

    def store(self, shelf: str, item: str, count: int) -> None:
        if shelf not in self.shelves:
            raise KeyError(f"Shelf '{shelf}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if item not in self.shelves[shelf]:
            self.shelves[shelf][item] = 0
        self.shelves[shelf][item] += count

    def take(self, shelf: str, item: str, count: int) -> None:
        if shelf not in self.shelves:
            raise KeyError(f"Shelf '{shelf}' does not exist")
        if item not in self.shelves[shelf] or self.shelves[shelf][item] < count:
            raise NotEnoughItems(f"Not enough items of '{item}' on shelf '{shelf}'")
        self.shelves[shelf][item] -= count
        if self.shelves[shelf][item] == 0:
            del self.shelves[shelf][item]

    def get_count(self, shelf: str, item: str) -> int:
        if shelf not in self.shelves:
            raise KeyError(f"Shelf '{shelf}' does not exist")
        return self.shelves[shelf].get(item, 0)

    def get_items(self, shelf: str) -> list[str]:
        if shelf not in self.shelves:
            raise KeyError(f"Shelf '{shelf}' does not exist")
        return sorted(self.shelves[shelf].keys())

    def get_shelves(self) -> list[str]:
        return self.shelf_order
```
