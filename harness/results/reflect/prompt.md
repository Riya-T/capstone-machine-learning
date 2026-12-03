A code-writing model (the writer) writes Python classes from specifications. Later, another model (the editor) is asked to make a series of changes to each class, and hidden tests check every change. Below are classes the writer wrote, with no advice on design, and the first change the editor was asked to make to each. For some the change worked. For others it failed, and you see the editor's attempt as a diff and how many of the change's hidden tests passed.

### Example 1

The writer's class:
```python
# file: blood_bank.py
class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self.fridges = {}

    def add_fridge(self, name: str) -> None:
        if name in self.fridges:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        self.fridges[name] = {}

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            self.fridges[fridge][blood_type] = 0
        self.fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        if self.fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self.fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer from and to the same fridge.")
        if from_fridge not in self.fridges:
            raise KeyError(f"Fridge '{from_fridge}' does not exist.")
        if to_fridge not in self.fridges:
            raise KeyError(f"Fridge '{to_fridge}' does not exist.")
        total_transferred = 0
        for blood_type, count in list(self.fridges[from_fridge].items()):
            self.take(from_fridge, blood_type, count)
            self.store(to_fridge, blood_type, count)
            total_transferred += count
        return total_transferred

    def retire_fridge(self, name: str, into: str) -> int:
        if name == into:
            raise ValueError("Cannot retire and move to the same fridge.")
        if name not in self.fridges:
            raise KeyError(f"Fridge '{name}' does not exist.")
        if into not in self.fridges:
            raise KeyError(f"Fridge '{into}' does not exist.")
        total_transferred = 0
        for blood_type, count in list(self.fridges[name].items()):
            self.take(name, blood_type, count)
            self.store(into, blood_type, count)
            total_transferred += count
        del self.fridges[name]
        return total_transferred

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            return 0
        return self.fridges[fridge][blood_type]

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self.fridges:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return sorted(self.fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return list(self.fridges.keys())
```

The editor's first change request:

Let `blood_bank.py` fill a hospital's order in one call: an order takes
units from several fridges, and either all of it goes out or none of it.

- Add `BloodBank.dispatch(order) -> int`. `order` is a non-empty list of
  `(fridge, blood_type, count)` tuples. `dispatch` takes the units of each
  tuple out of its fridge, as `take(fridge, blood_type, count)` would, one
  tuple after another in the order given, and returns the total number of
  units it took.
- The order succeeds or fails as a whole: if any tuple would make `take`
  raise (a fridge that is not in use, a count of 0 or less, or not enough
  units), `dispatch` raises that same error and changes nothing at all,
  not even for the tuples before it.
- Each tuple sees what the tuples before it took. The same fridge and blood
  type may appear in several tuples: two tuples that each take 3 units of
  `"O-"` from a fridge holding 5 raise `NotEnoughUnits`, while a fridge
  holding 6 gives both and is left with none.
- When several tuples would raise, which error is raised is unspecified. An
  empty order is unspecified.

All existing behavior must keep working.

Result: the change failed (no tests run; the editor stopped: max_turns). The editor's attempt:
```diff
--- before
+++ after
@@ -81 +81,32 @@
         return list(self.fridges.keys())
+
+    def dispatch(self, order) -> int:
+        if not order:
+            return 0
+
+        # Create a temporary state to simulate the dispatch
+        temp_fridges = {name: {blood_type: count for blood_type, count in fridge.items()} for name, fridge in self.fridges.items()}
+
+        try:
+            total_taken = 0
+            for fridge, blood_type, count in order:
+                if count <= 0:
+                    raise ValueError("Count must be greater than 0.")
+                if fridge not in temp_fridges:
+                    raise KeyError(f"Fridge '{fridge}' does not exist.")
+                if blood_type not in temp_fridges[fridge]:
+                    raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
+                if temp_fridges[fridge][blood_type] < count:
+                    raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
+                temp_fridges[fridge][blood_type] -= count
+                total_taken += count
+
+            # If all operations were successful, update the actual state
+            self.fridges = temp_fridges
+
+            return total_taken
+
+        except (BloodBankError, ValueError) as e:
+            # If any operation fails, revert to the original state
+            self.fridges = {name: {blood_type: count for blood_type, count in fridge.items()} for name, fridge in temp_fridges.items()}
+            raise e
```

### Example 2

The writer's class:
```python
# file: blood_bank.py
class BloodBankError(Exception):
    pass


class NotEnoughUnits(BloodBankError):
    pass


class BloodBank:
    def __init__(self):
        self.fridges = {}
        self.fridge_order = []

    def add_fridge(self, name: str) -> None:
        if name in self.fridge_order:
            raise BloodBankError(f"Fridge '{name}' already exists.")
        self.fridge_order.append(name)
        self.fridges[name] = {}

    def store(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge]:
            self.fridges[fridge][blood_type] = 0
        self.fridges[fridge][blood_type] += count

    def take(self, fridge: str, blood_type: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0.")
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        if blood_type not in self.fridges[fridge] or self.fridges[fridge][blood_type] < count:
            raise NotEnoughUnits(f"Not enough units of blood type '{blood_type}' in fridge '{fridge}'.")
        self.fridges[fridge][blood_type] -= count

    def transfer_all(self, from_fridge: str, to_fridge: str) -> int:
        if from_fridge not in self.fridge_order or to_fridge not in self.fridge_order:
            raise KeyError(f"One or both fridges '{from_fridge}' and '{to_fridge}' do not exist.")
        if from_fridge == to_fridge:
            raise ValueError("Cannot transfer units to the same fridge.")
        total_units = 0
        for blood_type, count in list(self.fridges[from_fridge].items()):
            self.take(from_fridge, blood_type, count)
            self.store(to_fridge, blood_type, count)
            total_units += count
        return total_units

    def retire_fridge(self, name: str, into: str) -> int:
        if name not in self.fridge_order or into not in self.fridge_order:
            raise KeyError(f"One or both fridges '{name}' and '{into}' do not exist.")
        if name == into:
            raise ValueError("Cannot retire a fridge into itself.")
        total_units = 0
        for blood_type, count in self.fridges[name].items():
            self.take(name, blood_type, count)
            self.store(into, blood_type, count)
            total_units += count
        self.fridge_order.remove(name)
        del self.fridges[name]
        return total_units

    def get_units(self, fridge: str, blood_type: str) -> int:
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return self.fridges[fridge].get(blood_type, 0)

    def get_blood_types(self, fridge: str) -> list[str]:
        if fridge not in self.fridge_order:
            raise KeyError(f"Fridge '{fridge}' does not exist.")
        return sorted(self.fridges[fridge].keys())

    def get_fridges(self) -> list[str]:
        return self.fridge_order
```

The editor's first change request:

Let `blood_bank.py` fill a hospital's order in one call: an order takes
units from several fridges, and either all of it goes out or none of it.

- Add `BloodBank.dispatch(order) -> int`. `order` is a non-empty list of
  `(fridge, blood_type, count)` tuples. `dispatch` takes the units of each
  tuple out of its fridge, as `take(fridge, blood_type, count)` would, one
  tuple after another in the order given, and returns the total number of
  units it took.
- The order succeeds or fails as a whole: if any tuple would make `take`
  raise (a fridge that is not in use, a count of 0 or less, or not enough
  units), `dispatch` raises that same error and changes nothing at all,
  not even for the tuples before it.
- Each tuple sees what the tuples before it took. The same fridge and blood
  type may appear in several tuples: two tuples that each take 3 units of
  `"O-"` from a fridge holding 5 raise `NotEnoughUnits`, while a fridge
  holding 6 gives both and is left with none.
- When several tuples would raise, which error is raised is unspecified. An
  empty order is unspecified.

All existing behavior must keep working.

Result: the change worked (hidden tests of the change passed: 14 of 14; earlier tests still passing: 39 of 39).

### Example 3

The writer's class:
```python
# file: drying.py
class DryingError(Exception):
    pass


class NotEnoughBundles(DryingError):
    pass


class DryingRoom:
    def __init__(self):
        self.racks = {}

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise DryingError(f"Rack '{name}' already exists")
        self.racks[name] = {}

    def hang(self, rack: str, herb: str, count: int) -> None:
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if herb not in self.racks[rack]:
            self.racks[rack][herb] = 0
        self.racks[rack][herb] += count

    def take_down(self, rack: str, herb: str, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if herb not in self.racks[rack] or self.racks[rack][herb] < count:
            raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{rack}'")
        self.racks[rack][herb] -= count
        if self.racks[rack][herb] == 0:
            del self.racks[rack][herb]

    def shift_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack == to_rack:
            raise ValueError("Cannot shift bundles to the same rack")
        if from_rack not in self.racks or to_rack not in self.racks:
            raise KeyError(f"One or both racks do not exist")
        moved_count = 0
        for herb, count in list(self.racks[from_rack].items()):
            self.take_down(from_rack, herb, count)
            self.hang(to_rack, herb, count)
            moved_count += count
        return moved_count

    def dismantle_rack(self, name: str, into: str) -> int:
        if name not in self.racks or into not in self.racks:
            raise KeyError(f"One or both racks do not exist")
        moved_count = 0
        for herb, count in list(self.racks[name].items()):
            self.take_down(name, herb, count)
            self.hang(into, herb, count)
            moved_count += count
        del self.racks[name]
        return moved_count

    def get_count(self, rack: str, herb: str) -> int:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self.racks[rack].get(herb, 0)

    def get_herbs(self, rack: str) -> list[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self.racks[rack].keys())

    def get_racks(self) -> list[str]:
        return list(self.racks.keys())
```

The editor's first change request:

Add an undo to `drying.py`, so a mistake in moving the bundles can be taken
back.

- Add `DryingRoom.undo() -> None`. It reverses the most recent successful
  call that has not been undone yet among `add_rack`, `hang`, `take_down`,
  `shift_all` and `dismantle_rack`, and any method added later that changes
  the room. Each further `undo` goes one call further back.
- Undoing a call puts every count, and the list of racks in its order, back
  to what they were just before that call. A call that changed several
  racks or herbs is undone as a whole by one `undo`:
  - an undone `shift_all` puts every bundle it moved back on `from_rack`
    and takes it off `to_rack`;
  - an undone `dismantle_rack` brings the rack back, with its bundles and
    at its original position in `get_racks()`, and takes those bundles off
    the rack they were moved to; its name is in use again;
  - an undone `take_down` of a herb's last bundles lists the herb again;
  - an undone `add_rack` removes the rack, and its name may then be added
    again.
- Calls that raised are not recorded, so `undo` skips them. Calls to any
  other method (the `get_` methods, and `undo` itself) are not recorded
  either and are never undone. There is no redo.
- With nothing left to undo, `undo` raises `DryingError` and changes
  nothing.

All existing behavior must keep working.

Result: the change failed (hidden tests of the change passed: 6 of 20; earlier tests still passing: 34 of 34). The editor's attempt:
```diff
--- before
+++ after
@@ -12,2 +12,33 @@
         self.racks = {}
+        self._undo_stack = []
+
+    def _record_state(self, operation, *args):
+        self._undo_stack.append((operation, args, self.racks.copy()))
+
+    def _undo_last_operation(self):
+        if not self._undo_stack:
+            raise DryingError("Nothing to undo")
+        operation, args, previous_state = self._undo_stack.pop()
+        self.racks = previous_state
+        if operation == "add_rack":
+            del self.racks[args[0]]
+        elif operation == "hang":
+            rack, herb, count = args
+            self.racks[rack][herb] -= count
+            if self.racks[rack][herb] == 0:
+                del self.racks[rack][herb]
+        elif operation == "take_down":
+            rack, herb, count = args
+            self.racks[rack][herb] += count
+        elif operation == "shift_all":
+            from_rack, to_rack = args
+            for herb, count in self.racks[to_rack].items():
+                self.take_down(to_rack, herb, count)
+                self.hang(from_rack, herb, count)
+        elif operation == "dismantle_rack":
+            name, into = args
+            for herb, count in self.racks[into].items():
+                self.take_down(into, herb, count)
+                self.hang(name, herb, count)
+            self.racks[name] = {}
 
@@ -16,2 +47,3 @@
             raise DryingError(f"Rack '{name}' already exists")
+        self._record_state("add_rack", name)
         self.racks[name] = {}
@@ -25,2 +57,3 @@
             self.racks[rack][herb] = 0
+        self._record_state("hang", rack, herb, count)
         self.racks[rack][herb] += count
@@ -32,2 +65,3 @@
             raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{rack}'")
+        self._record_state("take_down", rack, herb, count)
         self.racks[rack][herb] -= count
@@ -42,2 +76,3 @@
         moved_count = 0
+        self._record_state("shift_all", from_rack, to_rack)
         for herb, count in list(self.racks[from_rack].items()):
@@ -52,2 +87,3 @@
         moved_count = 0
+        self._record_state("dismantle_rack", name, into)
         for herb, count in list(self.racks[name].items()):
@@ -58,2 +94,5 @@
         return moved_count
+
+    def undo(self) -> None:
+        self._undo_last_operation()
 
```

### Example 4

The writer's class:
```python
# file: drying.py
class DryingError(Exception):
    pass


class NotEnoughBundles(DryingError):
    pass


class DryingRoom:
    def __init__(self):
        self.racks = {}

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise DryingError(f"Rack '{name}' already exists")
        self.racks[name] = {}

    def hang(self, rack: str, herb: str, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if herb not in self.racks[rack]:
            self.racks[rack][herb] = 0
        self.racks[rack][herb] += count

    def take_down(self, rack: str, herb: str, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if herb not in self.racks[rack] or self.racks[rack][herb] < count:
            raise NotEnoughBundles(f"Not enough bundles of '{herb}' on rack '{rack}'")
        self.racks[rack][herb] -= count
        if self.racks[rack][herb] == 0:
            del self.racks[rack][herb]

    def shift_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self.racks or to_rack not in self.racks:
            raise KeyError(f"One or both racks '{from_rack}' and '{to_rack}' do not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot shift bundles between the same rack")
        moved_count = 0
        for herb, count in list(self.racks[from_rack].items()):
            self.take_down(from_rack, herb, count)
            self.hang(to_rack, herb, count)
            moved_count += count
        return moved_count

    def dismantle_rack(self, name: str, into: str) -> int:
        if name not in self.racks or into not in self.racks:
            raise KeyError(f"One or both racks '{name}' and '{into}' do not exist")
        moved_count = 0
        for herb, count in list(self.racks[name].items()):
            self.take_down(name, herb, count)
            self.hang(into, herb, count)
            moved_count += count
        del self.racks[name]
        return moved_count

    def get_count(self, rack: str, herb: str) -> int:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self.racks[rack].get(herb, 0)

    def get_herbs(self, rack: str) -> list[str]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self.racks[rack].keys())

    def get_racks(self) -> list[str]:
        return list(self.racks.keys())
```

The editor's first change request:

Add an undo to `drying.py`, so a mistake in moving the bundles can be taken
back.

- Add `DryingRoom.undo() -> None`. It reverses the most recent successful
  call that has not been undone yet among `add_rack`, `hang`, `take_down`,
  `shift_all` and `dismantle_rack`, and any method added later that changes
  the room. Each further `undo` goes one call further back.
- Undoing a call puts every count, and the list of racks in its order, back
  to what they were just before that call. A call that changed several
  racks or herbs is undone as a whole by one `undo`:
  - an undone `shift_all` puts every bundle it moved back on `from_rack`
    and takes it off `to_rack`;
  - an undone `dismantle_rack` brings the rack back, with its bundles and
    at its original position in `get_racks()`, and takes those bundles off
    the rack they were moved to; its name is in use again;
  - an undone `take_down` of a herb's last bundles lists the herb again;
  - an undone `add_rack` removes the rack, and its name may then be added
    again.
- Calls that raised are not recorded, so `undo` skips them. Calls to any
  other method (the `get_` methods, and `undo` itself) are not recorded
  either and are never undone. There is no redo.
- With nothing left to undo, `undo` raises `DryingError` and changes
  nothing.

All existing behavior must keep working.

Result: the change worked (hidden tests of the change passed: 20 of 20; earlier tests still passing: 34 of 34).

### Example 5

The writer's class:
```python
# file: cellar.py
class CellarError(Exception):
    pass


class NotEnoughBottles(CellarError):
    pass


class Cellar:
    def __init__(self):
        self.racks = {}
        self.rack_order = []

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise CellarError(f"Rack '{name}' already exists")
        self.racks[name] = {}
        self.rack_order.append(name)

    def store(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if vintage not in self.racks[rack]:
            self.racks[rack][vintage] = 0
        self.racks[rack][vintage] += count

    def take(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if vintage not in self.racks[rack]:
            raise NotEnoughBottles(f"No bottles of vintage {vintage} in rack '{rack}'")
        if self.racks[rack][vintage] < count:
            raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{rack}'")
        self.racks[rack][vintage] -= count

    def relocate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self.racks:
            raise KeyError(f"Rack '{from_rack}' does not exist")
        if to_rack not in self.racks:
            raise KeyError(f"Rack '{to_rack}' does not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot relocate bottles to the same rack")
        moved_count = 0
        for vintage, count in list(self.racks[from_rack].items()):
            self.take(from_rack, vintage, count)
            self.store(to_rack, vintage, count)
            moved_count += count
        return moved_count

    def decommission_rack(self, name: str, into: str) -> int:
        if name not in self.racks:
            raise KeyError(f"Rack '{name}' does not exist")
        if into not in self.racks:
            raise KeyError(f"Rack '{into}' does not exist")
        if name == into:
            raise ValueError("Cannot decommission a rack into itself")
        moved_count = 0
        for vintage, count in list(self.racks[name].items()):
            self.take(name, vintage, count)
            self.store(into, vintage, count)
            moved_count += count
        del self.racks[name]
        self.rack_order.remove(name)
        return moved_count

    def get_count(self, rack: str, vintage: int) -> int:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self.racks[rack].get(vintage, 0)

    def get_vintages(self, rack: str) -> list[int]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self.racks[rack].keys())

    def get_racks(self) -> list[str]:
        return self.rack_order
```

The editor's first change request:

Let several moves of bottles be made in `cellar.py` as one call that
succeeds or fails as a whole, for example when racks are rearranged for a
tasting and a half-done rearrangement would be worse than none.

- Add `Cellar.transfer(moves) -> int`. `moves` is a list of one or more
  moves, each a tuple `(from_rack, to_rack, vintage, count)` that moves
  `count` bottles of `vintage` from `from_rack` to `to_rack`. The moves are
  made in the order listed, and the call returns how many bottles it moved
  in total (the sum of the counts).
- Each move follows the usual rules: a rack that is not in use raises
  `KeyError`; a count of 0 or less, or the same rack on both sides, raises
  `ValueError`; moving more bottles of a vintage than the rack has at that
  point raises `NotEnoughBottles`.
- Each move sees the racks as the earlier moves of the same call left
  them: a move may pass on bottles that an earlier move in the list brought
  into a rack, and two moves may take from the same rack as long as the
  rack has enough bottles for both.
- The call succeeds or fails as a whole: if any move raises, `transfer`
  raises that error and none of the moves happen, not even the moves listed
  before the one that failed.
- When the moves have more than one problem, which error is raised is
  unspecified.

All existing behavior must keep working.

Result: the change failed (hidden tests of the change passed: 8 of 17; earlier tests still passing: 37 of 37). The editor's attempt:
```diff
--- before
+++ after
@@ -80 +80,36 @@
         return self.rack_order
+
+    def transfer(self, moves) -> int:
+        total_moved = 0
+        try:
+            for from_rack, to_rack, vintage, count in moves:
+                if from_rack not in self.racks:
+                    raise KeyError(f"Rack '{from_rack}' does not exist")
+                if to_rack not in self.racks:
+                    raise KeyError(f"Rack '{to_rack}' does not exist")
+                if from_rack == to_rack:
+                    raise ValueError("Cannot transfer bottles to the same rack")
+                if count <= 0:
+                    raise ValueError("Count must be greater than 0")
+                if vintage not in self.racks[from_rack]:
+                    raise NotEnoughBottles(f"No bottles of vintage {vintage} in rack '{from_rack}'")
+                if self.racks[from_rack][vintage] < count:
+                    raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{from_rack}'")
+                self.racks[from_rack][vintage] -= count
+                if vintage not in self.racks[to_rack]:
+                    self.racks[to_rack][vintage] = 0
+                self.racks[to_rack][vintage] += count
+                total_moved += count
+        except (KeyError, ValueError, NotEnoughBottles) as e:
+            # Revert all moves if any error occurs
+            for from_rack, to_rack, vintage, count in reversed(moves):
+                if vintage in self.racks[to_rack]:
+                    self.racks[to_rack][vintage] -= count
+                    if self.racks[to_rack][vintage] == 0:
+                        del self.racks[to_rack][vintage]
+                if vintage in self.racks[from_rack]:
+                    self.racks[from_rack][vintage] += count
+                else:
+                    self.racks[from_rack][vintage] = count
+            raise e
+        return total_moved
```

### Example 6

The writer's class:
```python
# file: cellar.py
class CellarError(Exception):
    pass


class NotEnoughBottles(CellarError):
    pass


class Cellar:
    def __init__(self):
        self.racks = {}
        self.rack_order = []

    def add_rack(self, name: str) -> None:
        if name in self.racks:
            raise CellarError(f"Rack '{name}' already exists")
        self.racks[name] = {}
        self.rack_order.append(name)

    def store(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if count <= 0:
            raise ValueError("Count must be greater than 0")
        if vintage not in self.racks[rack]:
            self.racks[rack][vintage] = 0
        self.racks[rack][vintage] += count

    def take(self, rack: str, vintage: int, count: int) -> None:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        if vintage not in self.racks[rack] or self.racks[rack][vintage] < count:
            raise NotEnoughBottles(f"Not enough bottles of vintage {vintage} in rack '{rack}'")
        self.racks[rack][vintage] -= count
        if self.racks[rack][vintage] == 0:
            del self.racks[rack][vintage]

    def relocate_all(self, from_rack: str, to_rack: str) -> int:
        if from_rack not in self.racks or to_rack not in self.racks:
            raise KeyError(f"One or both racks '{from_rack}' and '{to_rack}' do not exist")
        if from_rack == to_rack:
            raise ValueError("Cannot relocate to the same rack")
        moved_count = 0
        for vintage, count in list(self.racks[from_rack].items()):
            self.take(from_rack, vintage, count)
            self.store(to_rack, vintage, count)
            moved_count += count
        return moved_count

    def decommission_rack(self, name: str, into: str) -> int:
        if name not in self.racks or into not in self.racks:
            raise KeyError(f"One or both racks '{name}' and '{into}' do not exist")
        if name == into:
            raise ValueError("Cannot decommission to the same rack")
        moved_count = self.relocate_all(name, into)
        del self.racks[name]
        self.rack_order.remove(name)
        return moved_count

    def get_count(self, rack: str, vintage: int) -> int:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return self.racks[rack].get(vintage, 0)

    def get_vintages(self, rack: str) -> list[int]:
        if rack not in self.racks:
            raise KeyError(f"Rack '{rack}' does not exist")
        return sorted(self.racks[rack].keys())

    def get_racks(self) -> list[str]:
        return self.rack_order
```

The editor's first change request:

Let several moves of bottles be made in `cellar.py` as one call that
succeeds or fails as a whole, for example when racks are rearranged for a
tasting and a half-done rearrangement would be worse than none.

- Add `Cellar.transfer(moves) -> int`. `moves` is a list of one or more
  moves, each a tuple `(from_rack, to_rack, vintage, count)` that moves
  `count` bottles of `vintage` from `from_rack` to `to_rack`. The moves are
  made in the order listed, and the call returns how many bottles it moved
  in total (the sum of the counts).
- Each move follows the usual rules: a rack that is not in use raises
  `KeyError`; a count of 0 or less, or the same rack on both sides, raises
  `ValueError`; moving more bottles of a vintage than the rack has at that
  point raises `NotEnoughBottles`.
- Each move sees the racks as the earlier moves of the same call left
  them: a move may pass on bottles that an earlier move in the list brought
  into a rack, and two moves may take from the same rack as long as the
  rack has enough bottles for both.
- The call succeeds or fails as a whole: if any move raises, `transfer`
  raises that error and none of the moves happen, not even the moves listed
  before the one that failed.
- When the moves have more than one problem, which error is raised is
  unspecified.

All existing behavior must keep working.

Result: the change worked (hidden tests of the change passed: 17 of 17; earlier tests still passing: 37 of 37).

Work out what about a class's design made the editor's changes succeed or fail, and turn it into advice for the writer, so that the editor's later changes succeed more often. The writer will not see the change requests, so the advice must be about how to write a class, not about any particular change.

Answer in exactly two sections.

## Analysis
A few sentences on why the changes failed or worked.

## Hint
Text that will be added to the writer's prompt as a "Design" section, for every specification. It must:
- start with one paragraph of instructions to the writer on how to write the class ("Write the class ...");
- then show one complete, small example class in a ```python block, for a made-up specification that differs from every class above (other names, another domain);
- show only the design: the example implements just its own small specification and adds no method that specification does not ask for;
- not mention any of the classes or change requests above, and not use the word "undo".
