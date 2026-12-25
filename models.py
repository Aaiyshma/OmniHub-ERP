"""
OmniHub - models.py
====================
Core OOP Models using Inheritance, Polymorphism, and Encapsulation.
Base Transaction class → OnlineOrder, InStoreSale, ServiceBooking
"""

import random
import string
import numpy as np
from datetime import datetime, date


def _short_id(length=8):
    """Generate a short random alphanumeric ID (replaces uuid4)."""
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=length))


# ─────────────────────────────────────────────
#  BASE CLASS: Transaction  (Inheritance root)
# ─────────────────────────────────────────────
class Transaction:
    """
    Abstract base for all financial transactions.
    Demonstrates ENCAPSULATION via private __cost_price.
    """

    # Tax constants (Polymorphism: subclasses override)
    TAX_RATE = 0.0

    def __init__(self, item_name: str, quantity: int, unit_price: float,
                 cost_price: float, customer_name: str = "Walk-in"):
        self.transaction_id   = _short_id(8)
        self.item_name        = item_name
        self.quantity         = quantity
        self.unit_price       = float(unit_price)
        self.__cost_price     = float(cost_price)   # ENCAPSULATED – private
        self.customer_name    = customer_name
        self.timestamp        = datetime.now()
        self.transaction_type = "Base"

    # ── Protected accessor for cost price ──────────────────────────────────
    def _get_cost_price(self) -> float:
        """Internal use only – cost data stays hidden from outside callers."""
        return self.__cost_price

    # ── Polymorphic method: each subclass supplies its own rate ────────────
    def calculate_tax(self) -> float:
        """Returns tax amount using numpy for precision."""
        return np.round(self.unit_price * self.quantity * self.TAX_RATE, 4)

    def subtotal(self) -> float:
        return np.round(self.unit_price * self.quantity, 4)

    def total(self) -> float:
        return np.round(self.subtotal() + self.calculate_tax(), 4)

    def gross_profit(self) -> float:
        return np.round(self.subtotal() - (self.__cost_price * self.quantity), 4)

    def to_dict(self) -> dict:
        return {
            "id":               self.transaction_id,
            "type":             self.transaction_type,
            "timestamp":        self.timestamp.strftime("%Y-%m-%d %H:%M"),
            "customer":         self.customer_name,
            "item":             self.item_name,
            "qty":              self.quantity,
            "unit_price":       self.unit_price,
            "subtotal":         self.subtotal(),
            "tax":              self.calculate_tax(),
            "total":            self.total(),
            "gross_profit":     self.gross_profit(),
        }

    def __repr__(self):
        return (f"[{self.transaction_type}] #{self.transaction_id} | "
                f"{self.item_name} x{self.quantity} | Total: PKR {self.total():,.2f}")


# ─────────────────────────────────────────────
#  SUBCLASS 1: OnlineOrder  (Inheritance)
# ─────────────────────────────────────────────
class OnlineOrder(Transaction):
    """
    Physical product sold online.
    Adds freight calculation via numpy.
    TAX_RATE = 17% GST (standard goods)
    """

    TAX_RATE = 0.17  # POLYMORPHISM – different rate from base

    def __init__(self, item_name, quantity, unit_price, cost_price,
                 customer_name, weight_kg: float, delivery_address: str,
                 freight_rate_per_kg: float = 80.0, base_freight: float = 150.0):
        super().__init__(item_name, quantity, unit_price, cost_price, customer_name)
        self.transaction_type   = "OnlineOrder"
        self.weight_kg          = float(weight_kg)
        self.delivery_address   = delivery_address
        self.delivery_status    = "Dispatched"
        self.tracking_id        = "TRK-" + _short_id(6)
        self._freight_rate      = float(freight_rate_per_kg)
        self._base_freight      = float(base_freight)
        self.freight_fee        = self._calculate_freight()

    def _calculate_freight(self) -> float:
        """Freight tiers using numpy: base + per_kg/kg above 1 kg."""
        base   = np.float64(self._base_freight)
        per_kg = np.float64(self._freight_rate)
        extra  = np.maximum(np.float64(self.weight_kg) - 1.0, 0.0)
        return float(np.round(base + per_kg * extra, 2))

    def total(self) -> float:
        return np.round(super().total() + self.freight_fee, 4)

    def update_delivery(self, status: str):
        valid = ["Dispatched", "In-Transit", "Out for Delivery", "Delivered", "Returned"]
        if status not in valid:
            raise ValueError(f"Invalid status. Choose from: {valid}")
        self.delivery_status = status

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "tracking_id":      self.tracking_id,
            "weight_kg":        self.weight_kg,
            "freight_fee":      self.freight_fee,
            "delivery_address": self.delivery_address,
            "delivery_status":  self.delivery_status,
        })
        return d


# ─────────────────────────────────────────────
#  SUBCLASS 2: InStoreSale  (Inheritance)
# ─────────────────────────────────────────────
class InStoreSale(Transaction):
    """
    Physical product sold at a brick-and-mortar location.
    TAX_RATE = 17% GST
    """

    TAX_RATE = 0.17  # POLYMORPHISM

    def __init__(self, item_name, quantity, unit_price, cost_price,
                 customer_name="Walk-in", payment_method="Cash",
                 loyalty_discount_pct: float = 0.0):
        super().__init__(item_name, quantity, unit_price, cost_price, customer_name)
        self.transaction_type      = "InStoreSale"
        self.payment_method        = payment_method
        self.loyalty_discount_pct  = float(loyalty_discount_pct)

    def loyalty_discount_amount(self) -> float:
        return np.round(self.subtotal() * (self.loyalty_discount_pct / 100), 4)

    def total(self) -> float:
        return np.round(super().total() - self.loyalty_discount_amount(), 4)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "payment_method":       self.payment_method,
            "loyalty_discount_pct": self.loyalty_discount_pct,
            "loyalty_discount_amt": self.loyalty_discount_amount(),
        })
        return d


# ─────────────────────────────────────────────
#  SUBCLASS 3: ServiceBooking  (Inheritance)
# ─────────────────────────────────────────────
class ServiceBooking(Transaction):
    """
    Professional / labor-based service (e.g., ceramic coating, consultancy).
    TAX_RATE = 13% (services) – POLYMORPHISM demo
    Linked inventory items are deducted from stock on completion.
    """

    TAX_RATE = 0.13  # POLYMORPHISM – different from physical goods

    def __init__(self, service_name, duration_hours: float, hourly_rate: float,
                 cost_per_hour: float, customer_name: str,
                 linked_inventory: dict = None):
        """
        linked_inventory = {"Liquid Wax": 0.5, "Microfibre Cloth": 2}
        Each key is an inventory item consumed during the service.
        """
        super().__init__(
            item_name    = service_name,
            quantity     = 1,
            unit_price   = np.round(float(duration_hours) * float(hourly_rate), 4),
            cost_price   = np.round(float(duration_hours) * float(cost_per_hour), 4),
            customer_name= customer_name,
        )
        self.transaction_type  = "ServiceBooking"
        self.duration_hours    = float(duration_hours)
        self.hourly_rate       = float(hourly_rate)
        self.linked_inventory  = linked_inventory or {}
        self.service_status    = "Booked"   # Booked → In-Progress → Completed

    def complete_service(self):
        self.service_status = "Completed"

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "duration_hours":   self.duration_hours,
            "hourly_rate":      self.hourly_rate,
            "linked_inventory": str(self.linked_inventory),
            "service_status":   self.service_status,
        })
        return d


# ─────────────────────────────────────────────
#  VENDOR  (Encapsulation of cost contracts)
# ─────────────────────────────────────────────
class Vendor:
    """Encapsulates vendor contract terms; bank details are private."""

    def __init__(self, name: str, contact: str, bank_account: str,
                 payment_terms_days: int = 30):
        self.vendor_id         = "VND-" + _short_id(6)
        self.name              = name
        self.contact           = contact
        self.__bank_account    = bank_account      # ENCAPSULATED
        self.payment_terms     = payment_terms_days
        self.purchase_orders   = []

    def get_masked_account(self) -> str:
        return "****" + self.__bank_account[-4:]

    def add_purchase_order(self, po):
        self.purchase_orders.append(po)

    def to_dict(self) -> dict:
        return {
            "vendor_id":      self.vendor_id,
            "name":           self.name,
            "contact":        self.contact,
            "payment_terms":  self.payment_terms,
        }

    def __repr__(self):
        return f"Vendor({self.name} | Terms: {self.payment_terms}d | Acc: {self.get_masked_account()})"


# ─────────────────────────────────────────────
#  CUSTOMER  (CRM + Loyalty engine)
# ─────────────────────────────────────────────
class Customer:
    """
    Tracks lifetime spend and applies loyalty tiers.
    Bank/card details are encapsulated.
    """

    TIERS = {
        "Bronze":   (0,       50_000,  0),
        "Silver":   (50_000,  150_000, 5),
        "Gold":     (150_000, 300_000, 10),
        "Platinum": (300_000, 9e9,     15),
    }

    def __init__(self, name: str, contact: str, bank_detail: str = ""):
        self.customer_id    = "CST-" + _short_id(6)
        self.name           = name
        self.contact        = contact
        self.__bank_detail  = bank_detail   # ENCAPSULATED
        self.lifetime_spend = 0.0
        self.transactions   = []

    def add_spend(self, amount: float):
        self.lifetime_spend = np.round(self.lifetime_spend + amount, 4)

    def loyalty_tier(self) -> str:
        for tier, (low, high, _) in self.TIERS.items():
            if low <= self.lifetime_spend < high:
                return tier
        return "Platinum"

    def loyalty_discount_pct(self) -> float:
        for _, (low, high, disc) in self.TIERS.items():
            if low <= self.lifetime_spend < high:
                return float(disc)
        return 15.0

    def to_dict(self) -> dict:
        return {
            "customer_id":    self.customer_id,
            "name":           self.name,
            "contact":        self.contact,
            "lifetime_spend": self.lifetime_spend,
        }

    def __repr__(self):
        return (f"Customer({self.name} | Tier: {self.loyalty_tier()} | "
                f"Spend: PKR {self.lifetime_spend:,.0f})")


# ─────────────────────────────────────────────
#  CHEQUE  (Post-dated cheque tracker)
# ─────────────────────────────────────────────
class Cheque:
    """Represents a post-dated cheque with maturity alert."""

    def __init__(self, cheque_no: str, amount: float,
                 maturity_date: date, party: str, direction: str = "Receivable"):
        self.cheque_no      = cheque_no
        self.amount         = float(amount)
        self.maturity_date  = maturity_date
        self.party          = party
        self.direction      = direction   # "Receivable" | "Payable"
        self.cleared        = False

    def days_to_maturity(self) -> int:
        return (self.maturity_date - date.today()).days

    def is_due_soon(self, within_days: int = 7) -> bool:
        return 0 <= self.days_to_maturity() <= within_days and not self.cleared

    def mark_cleared(self):
        self.cleared = True

    def __repr__(self):
        status = "CLEARED" if self.cleared else f"Due in {self.days_to_maturity()}d"
        return (f"Cheque #{self.cheque_no} | {self.direction} | "
                f"PKR {self.amount:,.0f} | {status}")


# ─────────────────────────────────────────────
#  PURCHASE ORDER  (Three-Way Match)
# ─────────────────────────────────────────────
class PurchaseOrder:
    """Used by the Audit engine for Three-Way Matching."""

    def __init__(self, vendor: Vendor, item: str, qty: int, unit_cost: float):
        self.po_id        = "PO-" + _short_id(6)
        self.vendor       = vendor
        self.item         = item
        self.qty_ordered  = qty
        self.unit_cost    = float(unit_cost)
        self.po_total     = np.round(qty * unit_cost, 4)
        self.bill_amount  = None   # set when vendor bill arrives
        self.qty_received = None   # set when stock arrives
        self.status       = "Pending"   # Pending | Matched | Discrepancy

    def receive_bill(self, bill_amount: float):
        self.bill_amount = float(bill_amount)
        self._three_way_match()

    def receive_goods(self, qty_received: int):
        self.qty_received = qty_received
        self._three_way_match()

    def _three_way_match(self):
        """Core audit: PO ↔ Bill ↔ Goods Received."""
        if self.bill_amount is None or self.qty_received is None:
            return  # waiting for remaining legs
        expected_cost = np.round(self.qty_received * self.unit_cost, 4)
        bill_matches  = np.isclose(self.bill_amount, expected_cost, rtol=0.01)
        qty_matches   = self.qty_received <= self.qty_ordered
        self.status   = "Matched" if (bill_matches and qty_matches) else "Discrepancy"

    def __repr__(self):
        return (f"PO({self.po_id}) | {self.vendor.name} | {self.item} x{self.qty_ordered} "
                f"| PKR {self.po_total:,.0f} | {self.status}")
