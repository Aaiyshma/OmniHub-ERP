"""
OmniHub - crm.py
=================
Customer Relationship Management:
  - Customer registry
  - Automatic loyalty tier upgrades (Bronze → Silver → Gold → Platinum)
  - CSV persistence
"""

import csv
import os
import pandas as pd

from models import Customer

CRM_FILE = "data/customers.csv"


class CRM:
    """
    COMPOSITION: owned by Business.
    Manages Customer objects, tracks lifetime spend, applies loyalty discounts.
    """

    def __init__(self):
        self._customers = {}
        self._load()

    # ══════════════════════════════════════════════════════════
    #  CUSTOMER CRUD
    # ══════════════════════════════════════════════════════════
    def register_customer(self, customer: Customer):
        self._customers[customer.customer_id] = customer
        self._save()
        print(f"  [CRM] Customer registered: {customer}")

    def get_customer(self, customer_id: str):
        return self._customers.get(customer_id)

    def find_by_name(self, name: str):
        for c in self._customers.values():
            if c.name.lower() == name.lower():
                return c
        return None

    def all_customers(self):
        return list(self._customers.values())

    def is_empty(self) -> bool:
        return len(self._customers) == 0

    # ══════════════════════════════════════════════════════════
    #  LOYALTY ENGINE
    # ══════════════════════════════════════════════════════════
    def update_spend(self, customer_id: str, amount: float):
        customer = self.get_customer(customer_id)
        if not customer:
            return
        old_tier = customer.loyalty_tier()
        customer.add_spend(amount)
        new_tier = customer.loyalty_tier()
        self._save()
        if old_tier != new_tier:
            disc = customer.loyalty_discount_pct()
            print(f"\n  TIER UPGRADE: {customer.name} is now {new_tier}! "
                  f"Discount unlocked: {disc}%")

    def get_loyalty_discount(self, customer_id: str) -> float:
        customer = self.get_customer(customer_id)
        return customer.loyalty_discount_pct() if customer else 0.0

    # ══════════════════════════════════════════════════════════
    #  ANALYTICS
    # ══════════════════════════════════════════════════════════
    def customer_report(self) -> pd.DataFrame:
        rows = [
            {
                "ID":             c.customer_id,
                "Name":           c.name,
                "Contact":        c.contact,
                "Lifetime Spend": c.lifetime_spend,
                "Tier":           c.loyalty_tier(),
                "Discount %":     c.loyalty_discount_pct(),
            }
            for c in self._customers.values()
        ]
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(rows).sort_values("Lifetime Spend", ascending=False)

    def top_customers(self, n: int = 5) -> pd.DataFrame:
        df = self.customer_report()
        return df.head(n) if not df.empty else df

    # ══════════════════════════════════════════════════════════
    #  CSV PERSISTENCE
    # ══════════════════════════════════════════════════════════
    _FIELDS = ["customer_id", "name", "contact", "lifetime_spend"]

    def _save(self):
        os.makedirs(os.path.dirname(CRM_FILE), exist_ok=True)
        with open(CRM_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._FIELDS)
            writer.writeheader()
            for c in self._customers.values():
                writer.writerow(c.to_dict())

    def _load(self):
        if not os.path.exists(CRM_FILE):
            return
        with open(CRM_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                c = Customer(name=row["name"], contact=row["contact"])
                c.customer_id    = row["customer_id"]
                c.lifetime_spend = float(row["lifetime_spend"])
                self._customers[c.customer_id] = c
