"""
OmniHub - audit.py
===================
Audit & Compliance:
  - Three-Way Match: PO ↔ Vendor Bill ↔ Goods Received
  - Vendor registry with CSV persistence
"""

import csv
import os
import pandas as pd

from models import PurchaseOrder, Vendor

VENDORS_FILE = "data/vendors.csv"
PO_FILE      = "data/purchase_orders.csv"


class AuditEngine:
    """
    COMPOSITION: owned by Business.
    Manages Vendor registry and Purchase Orders.
    Three-Way Match fires automatically when all three legs are present.
    """

    def __init__(self):
        self._vendors        = {}
        self._purchase_orders = []
        self._load()

    # ══════════════════════════════════════════════════════════
    #  VENDOR MANAGEMENT
    # ══════════════════════════════════════════════════════════
    def add_vendor(self, vendor: Vendor):
        self._vendors[vendor.vendor_id] = vendor
        self._save_vendors()
        print(f"  [Audit] Vendor added: {vendor}")

    def get_vendor(self, vendor_id: str):
        return self._vendors.get(vendor_id)

    def find_vendor_by_name(self, name: str):
        for v in self._vendors.values():
            if v.name.lower() == name.lower():
                return v
        return None

    def all_vendors(self):
        return list(self._vendors.values())

    def vendor_table(self):
        return [
            {
                "ID":            v.vendor_id,
                "Name":          v.name,
                "Contact":       v.contact,
                "Payment Terms": f"{v.payment_terms} days",
                "Bank Acc":      v.get_masked_account(),
            }
            for v in self._vendors.values()
        ]

    # ══════════════════════════════════════════════════════════
    #  PURCHASE ORDER LIFECYCLE
    # ══════════════════════════════════════════════════════════
    def create_po(self, vendor: Vendor, item: str,
                  qty: int, unit_cost: float) -> PurchaseOrder:
        po = PurchaseOrder(vendor, item, qty, unit_cost)
        vendor.add_purchase_order(po)
        self._purchase_orders.append(po)
        self._save_pos()
        print(f"\n  [Audit] PO Created: {po}")
        return po

    def receive_vendor_bill(self, po_id: str, bill_amount: float):
        po = self._find_po(po_id)
        po.receive_bill(bill_amount)
        self._save_pos()
        self._print_match_result(po)

    def receive_goods(self, po_id: str, qty_received: int):
        po = self._find_po(po_id)
        po.receive_goods(qty_received)
        self._save_pos()
        self._print_match_result(po)

    def _find_po(self, po_id: str) -> PurchaseOrder:
        for po in self._purchase_orders:
            if po.po_id == po_id:
                return po
        raise KeyError(f"PO '{po_id}' not found.")

    def _print_match_result(self, po: PurchaseOrder):
        if po.status == "Matched":
            print(f"  THREE-WAY MATCH PASSED for {po.po_id}  Payment Authorized.")
        elif po.status == "Discrepancy":
            print(f"  THREE-WAY MATCH FAILED for {po.po_id}  HOLD PAYMENT.")
            print(f"    PO Amount : {po.po_total:,.2f}")
            if po.bill_amount is not None:
                print(f"    Bill      : {po.bill_amount:,.2f}")
            if po.qty_received is not None:
                print(f"    Received  : {po.qty_received} / {po.qty_ordered} units")

    # ══════════════════════════════════════════════════════════
    #  REPORTS
    # ══════════════════════════════════════════════════════════
    def audit_report(self) -> pd.DataFrame:
        rows = [
            {
                "PO ID":        po.po_id,
                "Vendor":       po.vendor.name,
                "Item":         po.item,
                "Qty Ordered":  po.qty_ordered,
                "Qty Received": po.qty_received if po.qty_received is not None else "Pending",
                "PO Total":     po.po_total,
                "Bill Amount":  po.bill_amount  if po.bill_amount  is not None else "Pending",
                "Status":       po.status,
            }
            for po in self._purchase_orders
        ]
        return pd.DataFrame(rows) if rows else pd.DataFrame()

    def discrepancies(self) -> pd.DataFrame:
        df = self.audit_report()
        return df[df["Status"] == "Discrepancy"] if not df.empty else df

    # ══════════════════════════════════════════════════════════
    #  CSV PERSISTENCE
    # ══════════════════════════════════════════════════════════
    _VND_FIELDS = ["vendor_id", "name", "contact", "payment_terms"]
    _PO_FIELDS  = ["po_id", "vendor_id", "vendor_name", "item",
                   "qty_ordered", "unit_cost", "po_total",
                   "bill_amount", "qty_received", "status"]

    def _save_vendors(self):
        os.makedirs(os.path.dirname(VENDORS_FILE), exist_ok=True)
        with open(VENDORS_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._VND_FIELDS)
            writer.writeheader()
            for v in self._vendors.values():
                writer.writerow(v.to_dict())

    def _save_pos(self):
        os.makedirs(os.path.dirname(PO_FILE), exist_ok=True)
        with open(PO_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._PO_FIELDS)
            writer.writeheader()
            for po in self._purchase_orders:
                writer.writerow({
                    "po_id":        po.po_id,
                    "vendor_id":    po.vendor.vendor_id,
                    "vendor_name":  po.vendor.name,
                    "item":         po.item,
                    "qty_ordered":  po.qty_ordered,
                    "unit_cost":    po.unit_cost,
                    "po_total":     po.po_total,
                    "bill_amount":  po.bill_amount  if po.bill_amount  is not None else "",
                    "qty_received": po.qty_received if po.qty_received is not None else "",
                    "status":       po.status,
                })

    def _load(self):
        if os.path.exists(VENDORS_FILE):
            with open(VENDORS_FILE, "r", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    v = Vendor(
                        name               = row["name"],
                        contact            = row["contact"],
                        bank_account       = "****",
                        payment_terms_days = int(row["payment_terms"]),
                    )
                    v.vendor_id = row["vendor_id"]
                    self._vendors[v.vendor_id] = v

        if not os.path.exists(PO_FILE):
            return
        with open(PO_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                vendor = self._vendors.get(row["vendor_id"])
                if not vendor:
                    vendor = Vendor(row["vendor_name"], "", "****")
                    vendor.vendor_id = row["vendor_id"]
                    self._vendors[vendor.vendor_id] = vendor

                po = PurchaseOrder(
                    vendor    = vendor,
                    item      = row["item"],
                    qty       = int(row["qty_ordered"]),
                    unit_cost = float(row["unit_cost"]),
                )
                po.po_id    = row["po_id"]
                po.po_total = float(row["po_total"])
                po.status   = row["status"]
                po.bill_amount  = float(row["bill_amount"])  if row["bill_amount"]  else None
                po.qty_received = int(row["qty_received"])   if row["qty_received"] else None
                self._purchase_orders.append(po)
