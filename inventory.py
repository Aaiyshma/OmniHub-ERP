"""
OmniHub - inventory.py
=======================
Inventory management with:
  - Smart Reorder Triggers (safety stock alerts + draft PO generation)
  - Service-to-Inventory linking (auto-deduct on service completion)
  - CSV persistence
"""

import csv
import os

DATA_FILE = "data/inventory.csv"


class InventoryItem:
    """Represents a single stock-keeping unit."""

    def __init__(self, name: str, sku: str, category: str,
                 qty: float, unit: str, safety_stock: float,
                 cost_price: float, selling_price: float,
                 vendor_name: str = ""):
        self.name          = name
        self.sku           = sku.upper()
        self.category      = category
        self.qty           = float(qty)
        self.unit          = unit
        self.safety_stock  = float(safety_stock)
        self.cost_price    = float(cost_price)
        self.selling_price = float(selling_price)
        self.vendor_name   = vendor_name

    def is_low_stock(self) -> bool:
        return self.qty <= self.safety_stock

    def add_stock(self, qty: float):
        self.qty += float(qty)

    def deduct_stock(self, qty: float):
        qty = float(qty)
        if qty > self.qty:
            raise ValueError(
                f"Insufficient stock for '{self.name}'. "
                f"Available: {self.qty} {self.unit}, Requested: {qty} {self.unit}."
            )
        self.qty -= qty

    # ── CSV field helpers ─────────────────────────────────────────────────
    @staticmethod
    def csv_headers():
        return ["sku", "name", "category", "qty", "unit",
                "safety_stock", "cost_price", "selling_price", "vendor_name"]

    def to_csv_row(self) -> dict:
        return {
            "sku":           self.sku,
            "name":          self.name,
            "category":      self.category,
            "qty":           self.qty,
            "unit":          self.unit,
            "safety_stock":  self.safety_stock,
            "cost_price":    self.cost_price,
            "selling_price": self.selling_price,
            "vendor_name":   self.vendor_name,
        }

    @classmethod
    def from_csv_row(cls, row: dict):
        return cls(
            name          = row["name"],
            sku           = row["sku"],
            category      = row["category"],
            qty           = float(row["qty"]),
            unit          = row["unit"],
            safety_stock  = float(row["safety_stock"]),
            cost_price    = float(row["cost_price"]),
            selling_price = float(row["selling_price"]),
            vendor_name   = row.get("vendor_name", ""),
        )

    def __repr__(self):
        alert = "  LOW STOCK" if self.is_low_stock() else ""
        return (f"[{self.sku}] {self.name} | "
                f"{self.qty} {self.unit} | "
                f"Safety: {self.safety_stock}{alert}")


class Inventory:
    """
    COMPOSITION: owned by the Business class.
    All persistence uses CSV via csv.DictReader / csv.DictWriter.
    """

    def __init__(self):
        self._items = {}
        self._load()

    # ── CRUD ──────────────────────────────────────────────────────────────
    def add_item(self, item: InventoryItem):
        if item.sku in self._items:
            raise ValueError(f"SKU '{item.sku}' already exists in inventory.")
        self._items[item.sku] = item
        self._save()
        print(f"  [+] Inventory: '{item.name}' ({item.sku}) added.")

    def get_item(self, sku: str):
        return self._items.get(sku.upper())

    def find_by_name(self, name: str):
        for item in self._items.values():
            if item.name.lower() == name.lower():
                return item
        return None

    def restock(self, sku: str, qty: float):
        item = self.get_item(sku)
        if not item:
            raise KeyError(f"SKU '{sku}' not found.")
        item.add_stock(qty)
        self._save()
        print(f"  [+] Restocked '{item.name}': +{qty} -> {item.qty} {item.unit}")

    def deduct(self, sku: str, qty: float, note: str = "Sale"):
        item = self.get_item(sku)
        if not item:
            raise KeyError(f"SKU '{sku}' not found in inventory.")
        item.deduct_stock(qty)
        self._save()
        self._check_reorder(item)

    def deduct_by_name(self, name: str, qty: float):
        item = self.find_by_name(name)
        if not item:
            raise KeyError(f"Item '{name}' not found in inventory.")
        self.deduct(item.sku, qty, note="Service consumption")

    def update_item(self, sku: str, field: str, value):
        """Update a single field of an existing item."""
        item = self.get_item(sku)
        if not item:
            raise KeyError(f"SKU '{sku}' not found.")
        if not hasattr(item, field):
            raise ValueError(f"Field '{field}' does not exist on InventoryItem.")
        setattr(item, field, value)
        self._save()

    # ── Smart Reorder Trigger ─────────────────────────────────────────────
    def _check_reorder(self, item: InventoryItem):
        if item.is_low_stock():
            reorder_qty = item.safety_stock * 3
            print(f"\n  REORDER ALERT: '{item.name}' is at {item.qty} {item.unit} "
                  f"(safety stock: {item.safety_stock})")
            print(f"  --> Draft PO: Order {reorder_qty:.0f} {item.unit} "
                  f"from '{item.vendor_name or 'default vendor'}'")

    def check_all_alerts(self):
        return [i for i in self._items.values() if i.is_low_stock()]

    # ── Service-to-Inventory consumption ─────────────────────────────────
    def apply_service_consumption(self, linked_inventory: dict, service_name: str):
        """
        Deducts consumables used during a service.
        linked_inventory = {"Item Name": qty, ...}
        """
        print(f"\n  Service Consumption for '{service_name}':")
        for item_name, qty in linked_inventory.items():
            try:
                self.deduct_by_name(item_name, qty)
                print(f"    - '{item_name}': -{qty}")
            except KeyError:
                print(f"    - Warning: '{item_name}' not in inventory — skipped.")

    # ── Summary ───────────────────────────────────────────────────────────
    def all_items(self):
        return list(self._items.values())

    def summary_rows(self):
        return [
            {
                "SKU":          i.sku,
                "Name":         i.name,
                "Category":     i.category,
                "Qty":          i.qty,
                "Unit":         i.unit,
                "Safety Stock": i.safety_stock,
                "Cost Price":   i.cost_price,
                "Sell Price":   i.selling_price,
                "Vendor":       i.vendor_name,
                "Low Stock?":   "YES" if i.is_low_stock() else "No",
            }
            for i in self._items.values()
        ]

    def is_empty(self) -> bool:
        return len(self._items) == 0

    # ── CSV Persistence ───────────────────────────────────────────────────
    def _save(self):
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        with open(DATA_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=InventoryItem.csv_headers())
            writer.writeheader()
            for item in self._items.values():
                writer.writerow(item.to_csv_row())

    def _load(self):
        if not os.path.exists(DATA_FILE):
            return
        with open(DATA_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                item = InventoryItem.from_csv_row(row)
                self._items[item.sku] = item
