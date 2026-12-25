"""
OmniHub - main.py
==================
THE ENTRY POINT.  Run:   python main.py

Flow:
  1. First launch   → Business Profile Setup Wizard
  2. Return visits  → Loads saved profile → straight to Main Menu
"""

import os
from datetime import date, datetime

from business import Business

PROFILE_PATH = "data/profile.csv"


# ══════════════════════════════════════════════════════════════════════════
#  TERMINAL HELPERS
# ══════════════════════════════════════════════════════════════════════════
def clr():
    """Clear terminal — print blank lines."""
    print("\n" * 3)

def line(char="─", width=58):
    print(f"  {char * width}")

def header(title: str):
    line("═")
    print(f"  {title}")
    line("═")

def pause():
    input("\n  Press Enter to continue...")

def ask(prompt: str, default: str = "") -> str:
    hint = f" [{default}]" if default else ""
    val  = input(f"  > {prompt}{hint}: ").strip()
    return val if val else default

def ask_int(prompt: str, default: int = 1) -> int:
    raw = ask(prompt, str(default))
    try:
        return int(raw)
    except ValueError:
        print("  Invalid number — using default.")
        return default

def ask_float(prompt: str, default: float = 0.0) -> float:
    raw = ask(prompt, str(default))
    try:
        return float(raw)
    except ValueError:
        print("  Invalid number — using default.")
        return default

def ask_date(prompt: str) -> date:
    raw = ask(f"{prompt} (YYYY-MM-DD)")
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        print("  Invalid date format — using today.")
        return date.today()

def ask_choice(prompt: str, options: list) -> str:
    """Numbered choice list; returns the selected value."""
    for i, opt in enumerate(options, 1):
        print(f"    [{i}] {opt}")
    while True:
        raw = ask(prompt)
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print(f"  Please enter a number between 1 and {len(options)}.")

def confirm(prompt: str) -> bool:
    return ask(prompt + " (y/n)", "y").lower().startswith("y")


# ══════════════════════════════════════════════════════════════════════════
#  SETUP WIZARD  — runs ONLY on first launch
# ══════════════════════════════════════════════════════════════════════════
def run_setup_wizard() -> Business:
    clr()
    print("""
  ╔══════════════════════════════════════════════════════╗
  ║          Welcome to OmniHub ERP                      ║
  ║          Business Setup Wizard                       ║
  ╚══════════════════════════════════════════════════════╝

  Let's set up your business profile.
  This only runs once — your answers are saved automatically.
    """)
    pause()

    # ── Step 1: Business Identity ─────────────────────────────────────────
    clr()
    header("STEP 1 of 5 — Business Identity")
    print()

    biz_name = ""
    while not biz_name:
        biz_name = ask("What is the name of your business?")
        if not biz_name:
            print("  Business name cannot be empty.")

    print()
    print("  What industry does your business operate in?")
    industries = [
        "Retail / General Trade",
        "Food & Beverage",
        "Healthcare / Pharmacy",
        "Automotive / Detailing",
        "Construction / Real Estate",
        "IT / Technology Services",
        "Education / Tutoring",
        "Salon / Beauty & Wellness",
        "Logistics / Freight",
        "Manufacturing",
        "Consultancy / Professional Services",
        "Other",
    ]
    industry = ask_choice("Select your industry", industries)

    if industry == "Other":
        industry = ask("Describe your industry")

    # ── Step 2: Business Type ─────────────────────────────────────────────
    clr()
    header("STEP 2 of 5 — Nature of Business")
    print(f"""
  Business: {biz_name}
  Industry: {industry}

  Does your business deal in physical Products,
  provide Services, or both?
    """)

    biz_types = ["Products only", "Services only", "Both Products and Services"]
    biz_type_full = ask_choice("Select your business model", biz_types)

    type_map = {
        "Products only":                "Products",
        "Services only":                "Services",
        "Both Products and Services":   "Both",
    }
    biz_type = type_map[biz_type_full]

    # ── Step 3: Currency & Locale ─────────────────────────────────────────
    clr()
    header("STEP 3 of 5 — Currency & Locale")
    print(f"""
  Business: {biz_name}
  Model   : {biz_type_full}

  What currency symbol should OmniHub use on receipts
  and financial statements?
  Examples: PKR, USD, GBP, EUR, AED, INR
    """)
    currency = ask("Currency symbol", "PKR").upper()

    # ── Step 4: Delivery / Freight (only if Products involved) ───────────
    freight_rate = 80.0
    base_freight = 150.0

    if biz_type in ("Products", "Both"):
        clr()
        header("STEP 4 of 5 — Delivery & Freight Settings")
        print(f"""
  Since you sell physical products, OmniHub will calculate
  shipping fees automatically for online orders.

  Current defaults:
    Base delivery charge  : {base_freight}
    Extra charge per kg   : {freight_rate}  (above first 1 kg)

  You can leave these as-is or enter your own rates.
        """)
        if confirm("Customise freight rates?"):
            base_freight = ask_float(f"Base delivery fee ({currency})", base_freight)
            freight_rate = ask_float(f"Extra charge per kg ({currency})", freight_rate)
    else:
        clr()
        header("STEP 4 of 5 — Freight")
        print("\n  Freight settings are not required for a services-only business.")
        print("  Skipping this step.\n")
        pause()

    # ── Step 5: Confirm & Save ────────────────────────────────────────────
    clr()
    header("STEP 5 of 5 — Confirm Your Profile")
    print(f"""
  Business Name  : {biz_name}
  Industry       : {industry}
  Business Model : {biz_type_full}
  Currency       : {currency}
  Base Freight   : {base_freight}
  Freight/kg     : {freight_rate}
    """)

    if not confirm("Save this profile and continue?"):
        print("\n  Setup cancelled. Re-run main.py to start again.")
        raise SystemExit(0)

    biz = Business(
        name          = biz_name,
        business_type = biz_type,
        currency      = currency,
        industry      = industry,
        freight_rate  = freight_rate,
        base_freight  = base_freight,
    )
    biz.save_profile()

    print(f"""
  Profile saved!

  OmniHub is now configured for:
  "{biz_name}" — {industry}

  Next, let's set up your initial data.
  You can add vendors, inventory, and customers
  from the main menu at any time.
    """)
    pause()
    return biz


# ══════════════════════════════════════════════════════════════════════════
#  FIRST-RUN CHECKLIST
# ══════════════════════════════════════════════════════════════════════════
def run_first_run_checklist(biz: Business):
    clr()
    header("INITIAL SETUP CHECKLIST")
    print(f"""
  Great! Your business profile is saved.

  Let's walk through the initial setup for "{biz.name}".
  Each step is optional — you can skip any of them and
  add data later from the main menu.
    """)

    if biz.business_type in ("Products", "Both"):
        print()
        line()
        print("  STEP A — Add Suppliers / Vendors")
        line()
        print("""
  Vendors are your suppliers. OmniHub uses them for
  Purchase Orders and the Three-Way Match audit.
        """)
        if confirm("Add a vendor now?"):
            while True:
                _wizard_add_vendor(biz)
                if not confirm("Add another vendor?"):
                    break

    if biz.business_type in ("Products", "Both"):
        print()
        line()
        print("  STEP B — Add Opening Inventory")
        line()
        print("""
  Add the products or raw materials you currently
  have in stock. You can always add more later.
        """)
        if confirm("Add an inventory item now?"):
            while True:
                _wizard_add_inventory(biz)
                if not confirm("Add another item?"):
                    break

    if biz.business_type in ("Services", "Both"):
        print()
        line()
        print("  STEP C — Add Service Consumables (optional)")
        line()
        print("""
  If your services use physical materials (e.g. chemicals,
  paper, tools), track them here so OmniHub deducts them
  automatically when a service is completed.
        """)
        if confirm("Add service consumables to inventory?"):
            while True:
                _wizard_add_inventory(biz, category_default="Consumable")
                if not confirm("Add another consumable?"):
                    break

    print()
    line()
    print("  STEP D — Register Existing Customers (optional)")
    line()
    print("""
  Register customers to track their purchase history
  and unlock the loyalty discount engine.
  (New customers can also be added at point of sale.)
    """)
    if confirm("Register a customer now?"):
        while True:
            _wizard_add_customer(biz)
            if not confirm("Add another customer?"):
                break

    print(f"""

  Initial setup complete!
  You're ready to use OmniHub for "{biz.name}".
    """)
    pause()


# ══════════════════════════════════════════════════════════════════════════
#  WIZARD HELPERS
# ══════════════════════════════════════════════════════════════════════════
def _wizard_add_vendor(biz: Business):
    print()
    name    = ask("Vendor / Supplier name")
    contact = ask("Contact number or email")
    bank    = ask("Bank account number (stored securely, masked in reports)")
    terms   = ask_int("Payment terms (days)", 30)
    try:
        v = biz.add_vendor(name, contact, bank, terms)
        print(f"\n  Vendor added. ID: {v.vendor_id}  (note this for Purchase Orders)")
    except Exception as e:
        print(f"  Error: {e}")


def _wizard_add_inventory(biz: Business, category_default: str = "Physical"):
    print()
    name     = ask("Item name")
    sku      = ask("SKU code (e.g. PROD-001)")
    print("  Category options: Physical, Raw Material, Consumable, Finished Good")
    category = ask("Category", category_default)
    qty      = ask_float("Opening quantity on hand")
    unit     = ask("Unit of measure  (pcs / kg / L / box / etc.)", "pcs")
    safety   = ask_float("Safety stock level  (reorder alert triggers at this qty)")
    cost     = ask_float(f"Cost price ({biz.currency})")
    sell     = ask_float(f"Selling price ({biz.currency})")

    vendors = biz.audit.all_vendors()
    vendor_name = ""
    if vendors:
        print("\n  Link this item to a supplier (optional):")
        v_names = [v.name for v in vendors] + ["Skip"]
        choice  = ask_choice("Select supplier", v_names)
        if choice != "Skip":
            vendor_name = choice
    try:
        biz.add_inventory_item(name, sku, category, qty, unit,
                               safety, cost, sell, vendor_name)
    except ValueError as e:
        print(f"  Error: {e}")


def _wizard_add_customer(biz: Business):
    print()
    name    = ask("Customer full name")
    contact = ask("Phone or email")
    bank    = ask("Bank / payment detail (optional, stored securely)", "")
    biz.register_customer(name, contact, bank)


# ══════════════════════════════════════════════════════════════════════════
#  SUB-MENUS
# ══════════════════════════════════════════════════════════════════════════

def menu_inventory(biz: Business):
    while True:
        clr()
        header("INVENTORY MANAGEMENT")
        print("""
  [1] View current inventory
  [2] Add new item
  [3] Restock an item
  [4] Check low-stock alerts
  [0] Back to main menu
        """)
        choice = ask("Option")

        if choice == "1":
            biz.show_inventory()
        elif choice == "2":
            _wizard_add_inventory(biz)
        elif choice == "3":
            biz.show_inventory()
            sku = ask("Enter SKU to restock")
            qty = ask_float("Quantity to add")
            try:
                biz.restock_item(sku, qty)
            except KeyError as e:
                print(f"  Error: {e}")
        elif choice == "4":
            alerts = biz.inventory.check_all_alerts()
            if not alerts:
                print("\n  All stock levels are healthy.")
            else:
                print(f"\n  LOW STOCK ALERTS ({len(alerts)} item(s)):")
                for item in alerts:
                    print(f"    {item}")
        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def menu_sales(biz: Business):
    while True:
        clr()
        header("SALES & TRANSACTIONS")

        options = []
        if biz.business_type in ("Products", "Both"):
            options += [
                ("1", "New online order   (product + delivery)"),
                ("2", "New in-store sale  (product + walk-in)"),
            ]
        if biz.business_type in ("Services", "Both"):
            options += [("3", "New service booking")]
        options += [("0", "Back to main menu")]

        print()
        for key, label in options:
            print(f"  [{key}] {label}")
        print()
        choice = ask("Option")

        if choice == "1" and biz.business_type in ("Products", "Both"):
            clr()
            header("New Online Order")
            biz.show_inventory()
            sku     = ask("Product SKU")
            qty     = ask_int("Quantity")
            cust    = ask("Customer name", "Walk-in")
            address = ask("Delivery address")
            try:
                biz.sell_online(sku, qty, cust, address)
            except (KeyError, ValueError) as e:
                print(f"  Error: {e}")

        elif choice == "2" and biz.business_type in ("Products", "Both"):
            clr()
            header("New In-Store Sale")
            biz.show_inventory()
            sku     = ask("Product SKU")
            qty     = ask_int("Quantity")
            cust    = ask("Customer name", "Walk-in")
            payment = ask("Payment method  (Cash / Card / Cheque)", "Cash")
            try:
                biz.sell_instore(sku, qty, cust, payment)
            except (KeyError, ValueError) as e:
                print(f"  Error: {e}")

        elif choice == "3" and biz.business_type in ("Services", "Both"):
            clr()
            header("New Service Booking")
            service  = ask("Service name  (e.g. Website Design, Consultation, Repair)")
            hours    = ask_float("Duration (hours)")
            rate     = ask_float(f"Your hourly rate ({biz.currency})")
            cost_hr  = ask_float(f"Your cost per hour ({biz.currency})")
            cust     = ask("Customer name")

            linked = {}
            if biz.business_type == "Both" and not biz.inventory.is_empty():
                print("\n  Does this service consume any inventory items?")
                print("  (Enter each item and quantity used, or press Enter to skip)")
                while True:
                    item_name = ask("Inventory item name (or Enter to finish)", "").strip()
                    if not item_name:
                        break
                    item_qty = ask_float(f"  Quantity of '{item_name}' used")
                    linked[item_name] = item_qty

            try:
                biz.book_service(service, hours, rate, cost_hr, cust, linked)
            except (KeyError, ValueError) as e:
                print(f"  Error: {e}")

        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def menu_vendors(biz: Business):
    while True:
        clr()
        header("VENDORS & AUDIT  (Three-Way Match)")
        print("""
  [1] Add vendor / supplier
  [2] View all vendors
  [3] Create Purchase Order
  [4] Record vendor bill received     (Leg 2 of 3)
  [5] Record goods received           (Leg 3 of 3)
  [6] View full audit report
  [7] View discrepancies only
  [0] Back to main menu
        """)
        choice = ask("Option")

        if choice == "1":
            _wizard_add_vendor(biz)
        elif choice == "2":
            biz.show_vendors()
        elif choice == "3":
            biz.show_vendors()
            vid  = ask("Vendor ID")
            item = ask("Item / material name")
            qty  = ask_int("Quantity to order")
            cost = ask_float(f"Unit cost ({biz.currency})")
            try:
                po = biz.create_purchase_order(vid, item, qty, cost)
                print(f"\n  PO created: {po.po_id}  (save this ID)")
            except KeyError as e:
                print(f"  Error: {e}")
        elif choice == "4":
            po_id  = ask("Purchase Order ID")
            amount = ask_float(f"Bill amount from vendor ({biz.currency})")
            try:
                biz.receive_vendor_bill(po_id, amount)
            except KeyError as e:
                print(f"  Error: {e}")
        elif choice == "5":
            po_id = ask("Purchase Order ID")
            qty   = ask_int("Quantity actually received")
            try:
                biz.receive_goods(po_id, qty)
            except KeyError as e:
                print(f"  Error: {e}")
        elif choice == "6":
            biz.show_audit_report()
        elif choice == "7":
            df = biz.audit.discrepancies()
            if df.empty:
                print("\n  No discrepancies found.")
            else:
                print(f"\n  DISCREPANCIES:\n{df.to_string(index=False)}")
        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def menu_financials(biz: Business):
    while True:
        clr()
        header("FINANCIAL STATEMENTS")
        print("""
  [1] Profit & Loss Statement
  [2] Balance Sheet
  [3] Cash Flow Statement
  [4] Record an operating expense
  [0] Back to main menu
        """)
        choice = ask("Option")

        if choice == "1":
            month = ask("Filter by month? (YYYY-MM or Enter for all)", "").strip()
            biz.show_profit_and_loss(month if month else None)
        elif choice == "2":
            biz.show_balance_sheet()
        elif choice == "3":
            biz.show_cash_flow()
        elif choice == "4":
            print("\n  Common categories: Rent, Utilities, Salaries, Marketing, Repairs, Other")
            cat  = ask("Expense category")
            desc = ask("Description")
            amt  = ask_float(f"Amount ({biz.currency})")
            biz.record_expense(cat, desc, amt)
        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def menu_cheques(biz: Business):
    while True:
        clr()
        header("CHEQUE MANAGEMENT")
        print("""
  [1] Record a new cheque
  [2] View cheques due soon  (within 7 days)
  [3] Mark a cheque as cleared
  [0] Back to main menu
        """)
        choice = ask("Option")

        if choice == "1":
            print()
            no        = ask("Cheque number")
            amount    = ask_float(f"Amount ({biz.currency})")
            mat_date  = ask_date("Maturity / due date")
            party     = ask("Party name  (who issued / who to pay)")
            direction = ask_choice("Direction", ["Receivable", "Payable"])
            biz.add_cheque(no, amount, mat_date, party, direction)
        elif choice == "2":
            days = ask_int("Check within how many days?", 7)
            due  = biz.cheque_alerts(within_days=days)
            if not due:
                print(f"\n  No cheques due within {days} days.")
        elif choice == "3":
            no = ask("Cheque number to mark as cleared")
            try:
                biz.clear_cheque(no)
            except KeyError as e:
                print(f"  Error: {e}")
        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def menu_crm(biz: Business):
    while True:
        clr()
        header("CRM — CUSTOMER MANAGEMENT")
        print("""
  [1] Register new customer
  [2] View all customers & loyalty tiers
  [3] View top 5 customers by spend
  [0] Back to main menu
        """)
        choice = ask("Option")

        if choice == "1":
            _wizard_add_customer(biz)
        elif choice == "2":
            biz.show_crm_report()
        elif choice == "3":
            df = biz.crm.top_customers(5)
            if df.empty:
                print("\n  No customers on record yet.")
            else:
                print(f"\n  TOP 5 CUSTOMERS BY LIFETIME SPEND:\n")
                print(df.to_string(index=False))
        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def menu_reports(biz: Business):
    while True:
        clr()
        header("VISUAL REPORTS & DASHBOARD")
        print("""
  [1] Generate all 4 charts  (saved to reports/ folder)
  [2] Sales trend only
  [3] Profit vs Loss only
  [4] Revenue composition only
  [5] Cash flow forecast only
  [0] Back to main menu
        """)
        choice = ask("Option")

        if choice == "1":
            biz.generate_reports()
        elif choice == "2":
            import reports as rpt
            rpt.plot_sales_trend(biz.ledger.daily_revenue(30))
        elif choice == "3":
            import reports as rpt
            rpt.plot_profit_vs_loss(biz.ledger.profit_and_loss())
        elif choice == "4":
            import reports as rpt
            rpt.plot_revenue_composition(biz.ledger.revenue_by_type())
        elif choice == "5":
            import reports as rpt
            ops, cheq = biz.ledger.cash_flow()
            rpt.plot_cash_flow(ops, cheq)
        elif choice == "0":
            break
        else:
            print("  Invalid option.")
        pause()


def run_alerts(biz: Business):
    clr()
    header("SYSTEM-WIDE ALERTS")

    if biz.business_type in ("Products", "Both"):
        print("\n  INVENTORY LOW STOCK")
        line()
        alerts = biz.inventory.check_all_alerts()
        if not alerts:
            print("  All stock levels healthy.")
        else:
            for i in alerts:
                print(f"    {i}")

    print("\n  CHEQUES DUE IN NEXT 7 DAYS")
    line()
    due = biz.cheque_alerts(within_days=7)
    if not due:
        print("  No cheques due within 7 days.")

    pause()


# ══════════════════════════════════════════════════════════════════════════
#  MAIN MENU
# ══════════════════════════════════════════════════════════════════════════
def main_menu(biz: Business):
    while True:
        clr()
        now = datetime.now().strftime("%A, %d %B %Y  %H:%M")
        print(f"""
  ╔══════════════════════════════════════════════════════╗
  ║  OmniHub ERP                                         ║
  ║  {biz.name:<52}║
  ║  {biz.industry:<52}║
  ║  {now:<52}║
  ╚══════════════════════════════════════════════════════╝
        """)

        options = []
        if biz.business_type in ("Products", "Both"):
            options.append(("1", "Inventory Management"))
        options.append(("2", "Sales & Transactions"))
        options.append(("3", "Financial Statements    (P&L / Balance Sheet / Cash Flow)"))
        if biz.business_type in ("Products", "Both"):
            options.append(("4", "Vendors & Audit         (Three-Way Match)"))
        options.append(("5", "Cheque Management"))
        options.append(("6", "CRM & Customer Loyalty"))
        options.append(("7", "Visual Reports & Dashboard"))
        options.append(("8", "System Alerts           (Stock + Cheques)"))
        options.append(("0", "Exit"))

        for key, label in options:
            print(f"  [{key}]  {label}")

        print()
        choice = ask("Select option")

        if   choice == "1" and biz.business_type in ("Products", "Both"):
            menu_inventory(biz)
        elif choice == "2":
            menu_sales(biz)
        elif choice == "3":
            menu_financials(biz)
        elif choice == "4" and biz.business_type in ("Products", "Both"):
            menu_vendors(biz)
        elif choice == "5":
            menu_cheques(biz)
        elif choice == "6":
            menu_crm(biz)
        elif choice == "7":
            menu_reports(biz)
        elif choice == "8":
            run_alerts(biz)
        elif choice == "0":
            print(f"\n  Goodbye! All data for '{biz.name}' has been saved.\n")
            raise SystemExit(0)
        else:
            print("  Invalid option.")
            pause()


# ══════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":

    if not os.path.exists(PROFILE_PATH):
        biz = run_setup_wizard()
        run_first_run_checklist(biz)
    else:
        biz = Business.load_profile()
        if biz is None:
            print("  Error loading profile. Re-running setup...")
            biz = run_setup_wizard()
            run_first_run_checklist(biz)
        else:
            clr()
            print(f"""
  Welcome back to OmniHub!
  Business : {biz.name}
  Industry : {biz.industry}
  Model    : {biz.business_type}
            """)

    main_menu(biz)
