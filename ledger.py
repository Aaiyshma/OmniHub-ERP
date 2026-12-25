"""
OmniHub - ledger.py
====================
Financial Ledger:
  - Records all transactions, expenses, cheques
  - Generates the Big Three: P&L, Balance Sheet, Cash Flow
  - CSV persistence via csv.DictWriter/DictReader
"""

import csv
import os
from datetime import date, datetime

import pandas as pd
import numpy as np

from models import Transaction, Cheque

TRANSACTIONS_FILE = "data/transactions.csv"
EXPENSES_FILE     = "data/expenses.csv"
CHEQUES_FILE      = "data/cheques.csv"


class Ledger:
    """
    COMPOSITION: owned by Business.
    Stores all transactions and generates the 'Big Three' financial statements.
    Persistence: pure CSV.
    """

    def __init__(self):
        self._transactions = []
        self._expenses     = []
        self._cheques      = []
        self._load()

    # ══════════════════════════════════════════════════════════
    #  RECORDING
    # ══════════════════════════════════════════════════════════
    def record_transaction(self, tx: Transaction):
        self._transactions.append(tx.to_dict())
        self._save_transactions()
        print(f"  [Ledger] Recorded: {tx}")

    def record_expense(self, category: str, description: str,
                       amount: float, date_str: str = None):
        row = {
            "date":        date_str or datetime.now().strftime("%Y-%m-%d"),
            "category":    category,
            "description": description,
            "amount":      float(amount),
        }
        self._expenses.append(row)
        self._save_expenses()
        print(f"  [Ledger] Expense recorded: {description}  {amount:,.2f}")

    # ══════════════════════════════════════════════════════════
    #  CHEQUE MANAGEMENT
    # ══════════════════════════════════════════════════════════
    def add_cheque(self, cheque: Cheque):
        self._cheques.append(cheque)
        self._save_cheques()
        print(f"  [Ledger] Cheque added: {cheque}")

    def clear_cheque(self, cheque_no: str):
        for c in self._cheques:
            if c.cheque_no == cheque_no:
                c.mark_cleared()
                self._save_cheques()
                print(f"  [Ledger] Cheque #{cheque_no} marked CLEARED.")
                return
        raise KeyError(f"Cheque #{cheque_no} not found.")

    def cheque_alerts(self, within_days: int = 7):
        due = [c for c in self._cheques if c.is_due_soon(within_days)]
        if due:
            print(f"\n  CHEQUE ALERT — {len(due)} cheque(s) due within {within_days} days:")
            for c in due:
                print(f"    {c}")
        return due

    # ══════════════════════════════════════════════════════════
    #  INTERNAL DATAFRAME BUILDERS
    # ══════════════════════════════════════════════════════════
    def _tx_df(self) -> pd.DataFrame:
        if not self._transactions:
            return pd.DataFrame()
        df = pd.DataFrame(self._transactions)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["month"]     = df["timestamp"].dt.to_period("M").astype(str)
        df["day"]       = df["timestamp"].dt.date
        for col in ["subtotal", "tax", "total", "gross_profit"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        return df

    def _exp_df(self) -> pd.DataFrame:
        if not self._expenses:
            return pd.DataFrame(columns=["date", "category", "description", "amount", "month"])
        df = pd.DataFrame(self._expenses)
        df["date"]   = pd.to_datetime(df["date"])
        df["month"]  = df["date"].dt.to_period("M").astype(str)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        return df

    # ══════════════════════════════════════════════════════════
    #  BIG THREE — 1. PROFIT & LOSS
    # ══════════════════════════════════════════════════════════
    def profit_and_loss(self, month: str = None) -> pd.DataFrame:
        df  = self._tx_df()
        exp = self._exp_df()

        if df.empty:
            return pd.DataFrame()

        df["cogs"] = df["subtotal"] - df["gross_profit"]

        monthly = df.groupby("month").agg(
            Revenue      = ("total",  "sum"),
            COGS         = ("cogs",   "sum"),
            Transactions = ("id",     "count"),
        ).reset_index()

        if not exp.empty:
            exp_m = exp.groupby("month")["amount"].sum().reset_index()
            exp_m.columns = ["month", "OpExpenses"]
            monthly = monthly.merge(exp_m, on="month", how="left")
        else:
            monthly["OpExpenses"] = 0.0

        monthly["OpExpenses"]  = monthly["OpExpenses"].fillna(0)
        monthly["GrossProfit"] = np.round(monthly["Revenue"] - monthly["COGS"], 2)
        monthly["NetIncome"]   = np.round(monthly["GrossProfit"] - monthly["OpExpenses"], 2)
        monthly["GrossMargin"] = np.round(
            (monthly["GrossProfit"] / monthly["Revenue"].replace(0, np.nan)) * 100, 1
        ).fillna(0)

        if month:
            monthly = monthly[monthly["month"] == month]

        return monthly[["month", "Revenue", "COGS", "GrossProfit",
                         "OpExpenses", "NetIncome", "GrossMargin", "Transactions"]]

    # ══════════════════════════════════════════════════════════
    #  BIG THREE — 2. BALANCE SHEET
    # ══════════════════════════════════════════════════════════
    def balance_sheet(self, inventory_value: float = 0.0) -> dict:
        df            = self._tx_df()
        total_revenue = float(df["total"].sum())                               if not df.empty else 0.0
        total_cogs    = float((df["subtotal"] - df["gross_profit"]).sum())     if not df.empty else 0.0

        receivables = sum(c.amount for c in self._cheques
                          if c.direction == "Receivable" and not c.cleared)
        payables    = sum(c.amount for c in self._cheques
                          if c.direction == "Payable"    and not c.cleared)

        cash         = np.round(total_revenue - total_cogs, 2)
        total_assets = np.round(cash + inventory_value + receivables, 2)
        total_liab   = np.round(payables, 2)
        equity       = np.round(total_assets - total_liab, 2)

        return {
            "ASSETS": {
                "Cash & Bank":         cash,
                "Inventory (at cost)": inventory_value,
                "Accounts Receivable": receivables,
                "Total Assets":        total_assets,
            },
            "LIABILITIES": {
                "Accounts Payable":  payables,
                "Total Liabilities": total_liab,
            },
            "EQUITY": {
                "Owner Equity": equity,
            },
        }

    # ══════════════════════════════════════════════════════════
    #  BIG THREE — 3. CASH FLOW
    # ══════════════════════════════════════════════════════════
    def cash_flow(self):
        df = self._tx_df()
        if df.empty:
            ops_df = pd.DataFrame(columns=["date", "cash_in", "cash_out", "net"])
        else:
            ops_df = df.groupby("day").agg(
                cash_in  = ("total", "sum"),
                cash_out = ("tax",   "sum"),
            ).reset_index().rename(columns={"day": "date"})
            ops_df["net"] = np.round(ops_df["cash_in"] - ops_df["cash_out"], 2)

        cheque_rows = [
            {
                "date":    c.maturity_date,
                "label":   f"Cheque #{c.cheque_no} ({c.direction})",
                "amount":  c.amount if c.direction == "Receivable" else -c.amount,
                "cleared": c.cleared,
            }
            for c in self._cheques
        ]
        cheque_df = pd.DataFrame(cheque_rows) if cheque_rows else pd.DataFrame()
        return ops_df, cheque_df

    # ══════════════════════════════════════════════════════════
    #  CHART DATA HELPERS
    # ══════════════════════════════════════════════════════════
    def daily_revenue(self, last_n_days: int = 30) -> pd.DataFrame:
        df = self._tx_df()
        if df.empty:
            return pd.DataFrame(columns=["day", "revenue"])
        daily = df.groupby("day")["total"].sum().reset_index()
        daily.columns = ["day", "revenue"]
        daily["day"]  = pd.to_datetime(daily["day"])
        cutoff = pd.Timestamp.today() - pd.Timedelta(days=last_n_days)
        return daily[daily["day"] >= cutoff].sort_values("day")

    def revenue_by_type(self) -> pd.Series:
        df = self._tx_df()
        if df.empty:
            return pd.Series(dtype=float)
        return df.groupby("type")["total"].sum()

    # ══════════════════════════════════════════════════════════
    #  CSV PERSISTENCE
    # ══════════════════════════════════════════════════════════
    _TX_FIELDS = ["id", "type", "timestamp", "customer", "item", "qty",
                  "unit_price", "subtotal", "tax", "total", "gross_profit",
                  "payment_method", "loyalty_discount_pct", "loyalty_discount_amt",
                  "tracking_id", "weight_kg", "freight_fee",
                  "delivery_address", "delivery_status",
                  "duration_hours", "hourly_rate", "linked_inventory", "service_status"]

    def _save_transactions(self):
        os.makedirs(os.path.dirname(TRANSACTIONS_FILE), exist_ok=True)
        with open(TRANSACTIONS_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._TX_FIELDS, extrasaction="ignore")
            writer.writeheader()
            for row in self._transactions:
                writer.writerow({k: row.get(k, "") for k in self._TX_FIELDS})

    def _load_transactions(self):
        if not os.path.exists(TRANSACTIONS_FILE):
            return
        with open(TRANSACTIONS_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            self._transactions = [dict(row) for row in reader]

    _EXP_FIELDS = ["date", "category", "description", "amount"]

    def _save_expenses(self):
        os.makedirs(os.path.dirname(EXPENSES_FILE), exist_ok=True)
        with open(EXPENSES_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._EXP_FIELDS)
            writer.writeheader()
            for row in self._expenses:
                writer.writerow(row)

    def _load_expenses(self):
        if not os.path.exists(EXPENSES_FILE):
            return
        with open(EXPENSES_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            self._expenses = [dict(row) for row in reader]

    _CHQ_FIELDS = ["cheque_no", "amount", "maturity_date", "party", "direction", "cleared"]

    def _save_cheques(self):
        os.makedirs(os.path.dirname(CHEQUES_FILE), exist_ok=True)
        with open(CHEQUES_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._CHQ_FIELDS)
            writer.writeheader()
            for c in self._cheques:
                writer.writerow({
                    "cheque_no":     c.cheque_no,
                    "amount":        c.amount,
                    "maturity_date": c.maturity_date.isoformat(),
                    "party":         c.party,
                    "direction":     c.direction,
                    "cleared":       c.cleared,
                })

    def _load_cheques(self):
        if not os.path.exists(CHEQUES_FILE):
            return
        with open(CHEQUES_FILE, "r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                cheque = Cheque(
                    cheque_no     = row["cheque_no"],
                    amount        = float(row["amount"]),
                    maturity_date = date.fromisoformat(row["maturity_date"]),
                    party         = row["party"],
                    direction     = row["direction"],
                )
                cheque.cleared = row["cleared"].lower() == "true"
                self._cheques.append(cheque)

    def _load(self):
        self._load_transactions()
        self._load_expenses()
        self._load_cheques()
