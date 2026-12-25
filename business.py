"""
OmniHub - business.py
======================
Business — the central controller using COMPOSITION.

Owns:
  - Inventory    (stock)
  - Ledger       (financials)
  - CRM          (customers)
  - AuditEngine  (vendors + three-way match)

All coordination flows through here.
"""

import csv
import os

import pandas as pd

from models import (
    OnlineOrder, InStoreSale, ServiceBooking,
    Vendor, Customer, Cheque, PurchaseOrder,
)
from inventory import Inventory, InventoryItem
from ledger    import Ledger
from crm       import CRM
from audit     import AuditEngine
import reports

PROFILE_FILE = "data/profile.csv"


class Business:
    """
    COMPOSITION: owns Inventory, Ledger, CRM, AuditEngine.
    Coordinates every user action.
    """

    def __init__(self, name: str, business_type: str,
                 currency: str, industry: str,
                 freight_rate: float = 80.0,
                 base_freight: float = 150.0):
        self.name          = name
        self.business_type = business_type   # "Products" | "Services" | "Both"
        self.currency      = currency
        self.industry      = industry
        self.freight_rate  = float(freight_rate)
        self.base_freight  = float(base_freight)

        # COMPOSITION
        self.inventory = Inventory()
        self.ledger    = Ledger()
        self.crm       = CRM()
        self.audit     = AuditEngine()

    # ══════════════════════════════════════════════════════════
    #  PROFILE PERSISTENCE
    # ══════════════════════════════════════════════════════════
    def save_profile(self):
        os.makedirs(os.path.dirname(PROFILE_FILE), exist_ok=True)
        with open(PROFILE_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["field", "value"])
            writer.writerow(["name",          self.name])
            writer.writerow(["business_type", self.business_type])
            writer.writerow(["currency",      self.currency])
            writer.writerow(["industry",      self.industry])
            writer.writerow(["freight_rate",  self.freight_rate])
            writer.writerow(["base_freight",  self.base_freight])

    @classmethod
    def load_profile(cls):
        if not os.path.exists(PROFILE_FILE):
            return None
        with open(PROFILE_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            data = {row["field"]: row["value"] for row in reader}
        return cls(
            name          = data["name"],
            business_type = data["business_type"],
            currency      = data["currency"],
            industry      = data["industry"],
            freight_rate  = float(data.get("freight_rate", 80)),
            base_freight  = float(data.get("base_freight", 150)),
        )

    # ══════════════════════════════════════════════════════════
    #  VENDOR MANAGEMENT
    # ══════════════════════════════════════════════════════════
    def add_vendor(self, name: str, contact: str,
                   bank_account: str, payment_terms: int) -> Vendor:
        v = Vendor(name, contact, bank_account, payment_terms)
        self.audit.add_vendor(v)
        return v

    def get_vendor(self, vendor_id: str) -> Vendor:
        v = self.audit.get_vendor(vendor_id)
        if not v:
            raise KeyError(f"Vendor '{vendor_id}' not found.")
        return v

    def show_vendors(self):
        rows = self.audit.vendor_table()
        if not rows:
            print("  No vendors registered yet.")
            return
        df = pd.DataFrame(rows)
        print(f"\n  {'─'*60}")
        print("  VENDOR REGISTRY")
        print(f"  {'─'*60}")
        print(df.to_string(index=False))

    # ══════════════════════════════════════════════════════════
    #  CUSTOMER MANAGEMENT
    # ══════════════════════════════════════════════════════════
    def register_customer(self, name: str, contact: str,
                          bank_detail: str = "") -> Customer:
        c = Customer(name, contact, bank_detail)
        self.crm.register_customer(c)
        return c

    # ══════════════════════════════════════════════════════════
    #  INVENTORY MANAGEMENT
    # ══════════════════════════════════════════════════════════
    def add_inventory_item(self, name, sku, category, qty,
                           unit, safety_stock, cost_price,
                           selling_price, vendor_name=""):
        item = InventoryItem(name, sku, category, qty, unit,
                             safety_stock, cost_price, selling_price,
                             vendor_name)
        self.inventory.add_item(item)

    def restock_item(self, sku: str, qty: float):
        self.inventory.restock(sku, qty)

    def show_inventory(self):
        rows = self.inventory.summary_rows()
        if not rows:
            print("  Inventory is empty.")
            return
        df = pd.DataFrame(rows)
        print(f"\n  {'─'*65}")
        print("  INVENTORY")
        print(f"  {'─'*65}")
        print(df.to_string(index=False))
        alerts = self.inventory.check_all_alerts()
        if alerts:
            print(f"\n  LOW STOCK: {[i.name for i in alerts]}")

    # ══════════════════════════════════════════════════════════
    #  SALES
    # ══════════════════════════════════════════════════════════
    def sell_online(self, item_sku: str, qty: int,
                    customer_name: str, delivery_address: str) -> OnlineOrder:
        inv_item = self.inventory.get_item(item_sku)
        if not inv_item:
            raise KeyError(f"SKU '{item_sku}' not found.")
        customer = self.crm.find_by_name(customer_name)
        order = OnlineOrder(
            item_name           = inv_item.name,
            quantity            = qty,
            unit_price          = inv_item.selling_price,
            cost_price          = inv_item.cost_price,
            customer_name       = customer_name,
            weight_kg           = 0.5 * qty,
            delivery_address    = delivery_address,
            freight_rate_per_kg = self.freight_rate,
            base_freight        = self.base_freight,
        )
        self.inventory.deduct(item_sku, qty)
        self.ledger.record_transaction(order)
        if customer:
            self.crm.update_spend(customer.customer_id, order.total())
        self._print_receipt(order)
        return order

    def sell_instore(self, item_sku: str, qty: int,
                     customer_name: str = "Walk-in",
                     payment_method: str = "Cash") -> InStoreSale:
        inv_item = self.inventory.get_item(item_sku)
        if not inv_item:
            raise KeyError(f"SKU '{item_sku}' not found.")
        customer     = self.crm.find_by_name(customer_name)
        discount_pct = self.crm.get_loyalty_discount(customer.customer_id) if customer else 0.0
        sale = InStoreSale(
            item_name            = inv_item.name,
            quantity             = qty,
            unit_price           = inv_item.selling_price,
            cost_price           = inv_item.cost_price,
            customer_name        = customer_name,
            payment_method       = payment_method,
            loyalty_discount_pct = discount_pct,
        )
        self.inventory.deduct(item_sku, qty)
        self.ledger.record_transaction(sale)
        if customer:
            self.crm.update_spend(customer.customer_id, sale.total())
        self._print_receipt(sale)
        return sale

    def book_service(self, service_name: str, duration_hours: float,
                     hourly_rate: float, cost_per_hour: float,
                     customer_name: str,
                     linked_inventory: dict = None) -> ServiceBooking:
        booking = ServiceBooking(
            service_name     = service_name,
            duration_hours   = duration_hours,
            hourly_rate      = hourly_rate,
            cost_per_hour    = cost_per_hour,
            customer_name    = customer_name,
            linked_inventory = linked_inventory or {},
        )
        if linked_inventory:
            self.inventory.apply_service_consumption(linked_inventory, service_name)
        booking.complete_service()
        self.ledger.record_transaction(booking)
        customer = self.crm.find_by_name(customer_name)
        if customer:
            self.crm.update_spend(customer.customer_id, booking.total())
        self._print_receipt(booking)
        return booking

    # ══════════════════════════════════════════════════════════
    #  CHEQUES & EXPENSES
    # ══════════════════════════════════════════════════════════
    def add_cheque(self, cheque_no, amount, maturity_date, party, direction="Receivable"):
        c = Cheque(cheque_no, amount, maturity_date, party, direction)
        self.ledger.add_cheque(c)

    def clear_cheque(self, cheque_no: str):
        self.ledger.clear_cheque(cheque_no)

    def cheque_alerts(self, within_days: int = 7):
        return self.ledger.cheque_alerts(within_days)

    def record_expense(self, category: str, description: str, amount: float):
        self.ledger.record_expense(category, description, amount)

    # ══════════════════════════════════════════════════════════
    #  AUDIT / PURCHASE ORDERS
    # ══════════════════════════════════════════════════════════
    def create_purchase_order(self, vendor_id: str, item: str,
                              qty: int, unit_cost: float) -> PurchaseOrder:
        vendor = self.get_vendor(vendor_id)
        return self.audit.create_po(vendor, item, qty, unit_cost)

    def receive_vendor_bill(self, po_id: str, bill_amount: float):
        self.audit.receive_vendor_bill(po_id, bill_amount)

    def receive_goods(self, po_id: str, qty_received: int):
        self.audit.receive_goods(po_id, qty_received)

    def show_audit_report(self):
        df = self.audit.audit_report()
        if df.empty:
            print("  No purchase orders on record.")
            return
        print(f"\n  {'─'*65}")
        print("  AUDIT REPORT — Three-Way Match")
        print(f"  {'─'*65}")
        print(df.to_string(index=False))
        disc = self.audit.discrepancies()
        if not disc.empty:
            print(f"\n  DISCREPANCIES:\n{disc.to_string(index=False)}")

    # ══════════════════════════════════════════════════════════
    #  FINANCIAL STATEMENTS
    # ══════════════════════════════════════════════════════════
    def show_profit_and_loss(self, month: str = None):
        df = self.ledger.profit_and_loss(month)
        if df is None or df.empty:
            print("  No P&L data available yet.")
            return
        print(f"\n  {'─'*65}")
        print("  PROFIT & LOSS STATEMENT" + (f"  [{month}]" if month else ""))
        print(f"  {'─'*65}")
        print(df.to_string(index=False))

    def show_balance_sheet(self):
        inv_value = sum(i.cost_price * i.qty for i in self.inventory.all_items())
        bs = self.ledger.balance_sheet(inventory_value=inv_value)
        print(f"\n  {'─'*50}")
        print("  BALANCE SHEET")
        print(f"  {'─'*50}")
        for section, items in bs.items():
            print(f"\n  {section}:")
            for k, v in items.items():
                print(f"    {k:<30}  {self.currency} {v:>12,.2f}")

    def show_cash_flow(self):
        ops_df, cheque_df = self.ledger.cash_flow()
        print(f"\n  {'─'*65}")
        print("  CASH FLOW STATEMENT")
        print(f"  {'─'*65}")
        if not ops_df.empty and "cash_in" in ops_df.columns:
            print("\n  Operating Flows:")
            print(ops_df.to_string(index=False))
        if not cheque_df.empty:
            print("\n  Cheque Schedule:")
            print(cheque_df.to_string(index=False))

    # ══════════════════════════════════════════════════════════
    #  CRM
    # ══════════════════════════════════════════════════════════
    def show_crm_report(self):
        df = self.crm.customer_report()
        if df.empty:
            print("  No customers registered yet.")
            return
        print(f"\n  {'─'*65}")
        print("  CRM — CUSTOMER LOYALTY REPORT")
        print(f"  {'─'*65}")
        print(df.to_string(index=False))

    # ══════════════════════════════════════════════════════════
    #  CHARTS
    # ══════════════════════════════════════════════════════════
    def generate_reports(self):
        reports.generate_dashboard(self.ledger, self.inventory)

    # ══════════════════════════════════════════════════════════
    #  RECEIPT PRINTER
    # ══════════════════════════════════════════════════════════
    def _print_receipt(self, tx):
        c = self.currency
        print(f"\n  {'─'*48}")
        print(f"  RECEIPT  #{tx.transaction_id}")
        print(f"  {'─'*48}")
        print(f"  Type      : {tx.transaction_type}")
        print(f"  Customer  : {tx.customer_name}")
        print(f"  Item      : {tx.item_name}")
        print(f"  Qty       : {tx.quantity}")
        print(f"  Subtotal  : {c} {tx.subtotal():>10,.2f}")
        print(f"  Tax       : {c} {tx.calculate_tax():>10,.2f}")
        if hasattr(tx, "freight_fee"):
            print(f"  Freight   : {c} {tx.freight_fee:>10,.2f}")
        if hasattr(tx, "loyalty_discount_amount"):
            d = tx.loyalty_discount_amount()
            if d > 0:
                print(f"  Discount  : {c} {d:>10,.2f}  ({tx.loyalty_discount_pct}%)")
        print(f"  {'─'*48}")
        print(f"  TOTAL     : {c} {tx.total():>10,.2f}")
        print(f"  {'─'*48}\n")
