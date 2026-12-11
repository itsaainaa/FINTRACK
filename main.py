"""
FinTrack - console (terminal) version.
Run with:  python main.py

All the logic lives in fintrack.py (Transaction + BudgetTracker classes).
This file is only the menu loop and the input prompts.
"""
from fintrack import (
    BudgetTracker, MONTHS, format_currency, format_date, parse_date,
)

DEFAULT_DATA_FILE = "transactions.txt"
DEFAULT_SESSION_FILE = "fintrack_session.txt"
DEFAULT_REPORT_FILE = "fintrack_report.txt"


# ---------------------------------------------------------------------------
# Input helpers - each one re-prompts in a while loop until the input is valid
# ---------------------------------------------------------------------------

def get_valid_amount(prompt: str) -> float:
    """Keep asking until the user types a valid number (indefinite loop)."""
    while True:
        text = input(prompt).strip().replace("$", "").replace(",", "")
        try:
            return float(text)
        except ValueError:
            print("  ! That is not a number. Try again (example: -12.50).")


def get_valid_date(prompt: str) -> str:
    """Keep asking until the user types a real MM/DD/YYYY date."""
    while True:
        text = input(prompt).strip()
        try:
            year, month, day = parse_date(text)
            return format_date(year, month, day)
        except ValueError as err:
            print(f"  ! {err}. Try again (example: 03/15/2026).")


def get_nonempty(prompt: str) -> str:
    """Keep asking until the user types something."""
    while True:
        text = input(prompt).strip()
        if text != "":
            return text
        print("  ! This cannot be empty.")


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------

def load_transactions(tracker: BudgetTracker) -> None:
    filename = input(f"Filename (Enter for {DEFAULT_DATA_FILE}): ").strip()
    if filename == "":
        filename = DEFAULT_DATA_FILE
    try:
        count, errors = tracker.load_from_file(filename)
    except FileNotFoundError:
        print(f"  ! File '{filename}' not found.")
        return
    print(f"Loaded {count} transactions from {filename}.")
    for error in errors:
        print(f"  ! Skipped - {error}")


def view_transactions(tracker: BudgetTracker) -> None:
    if not tracker.transactions:
        print("No transactions yet. Use option 1 to load a file.")
        return
    header = f"{'Date':<12} | {'Description':<20} | {'Category':<15} | {'Amount':>12}"
    print("\n" + header)
    print("-" * len(header))
    for transaction in tracker.transactions:
        print(transaction)
    print("-" * len(header))
    total = 0.0
    for transaction in tracker.transactions:
        total += transaction.amount
    print(f"{len(tracker.transactions)} transactions, net total {format_currency(total)}")


def add_transaction(tracker: BudgetTracker) -> None:
    print("\n-- Add a new transaction --")
    date = get_valid_date("Date (MM/DD/YYYY): ")
    description = get_nonempty("Description: ")
    category = get_nonempty("Category: ")
    amount = get_valid_amount("Amount (negative = expense, positive = income/refund): ")
    transaction = tracker.add_transaction(date, description, category, amount)
    print(f"Added: {transaction}")


def ask_period() -> tuple:
    """Ask for a month like 03/2026. Blank = all time. Returns (year, month)."""
    while True:
        text = input("Month as MM/YYYY (Enter for all time): ").strip()
        if text == "":
            return None, None
        parts = text.split("/")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            month, year = int(parts[0]), int(parts[1])
            if 1 <= month <= 12:
                return year, month
        print("  ! Please type something like 03/2026, or just press Enter.")


def category_summary(tracker: BudgetTracker) -> None:
    if not tracker.transactions:
        print("No transactions yet.")
        return
    year, month = ask_period()
    rows = tracker.category_summary(year, month)
    if month is None:
        print("\n(All time: spending shown is the AVERAGE per month)")
    else:
        print(f"\n(Spending for {MONTHS[month - 1]} {year})")
    print(f"{'Category':<15}{'Spent':>12}{'Limit':>12}{'Used':>8}  Flag")
    print("-" * 60)
    for row in rows:
        limit = format_currency(row["limit"]) if row["limit"] is not None else "-"
        used = f"{row['percent']:.0f}%" if row["limit"] is not None else "-"
        flag = "*** OVER BUDGET ***" if row["over"] else ""
        print(f"{row['category']:<15}{format_currency(row['spent']):>12}"
              f"{limit:>12}{used:>8}  {flag}")


def monthly_matrix(tracker: BudgetTracker) -> None:
    if not tracker.transactions:
        print("No transactions yet.")
        return
    print("\nMONTHLY MATRIX (net totals; negative = money spent)\n")
    print(tracker.format_monthly_matrix())


def set_budget_limit(tracker: BudgetTracker) -> None:
    print("\n-- Set a monthly budget limit --")
    known = tracker.categories()
    if known:
        print("Known categories: " + ", ".join(known))
    category = get_nonempty("Category: ")
    while True:
        limit = get_valid_amount("Monthly limit in dollars (0 removes the limit): ")
        if limit >= 0:
            break
        print("  ! A limit cannot be negative.")
    tracker.set_budget_limit(category, limit)
    if limit > 0:
        print(f"Limit for {category} set to {format_currency(limit)} per month.")
    else:
        print(f"Limit for {category} removed.")


def refund_matches(tracker: BudgetTracker) -> None:
    matches = tracker.find_refund_matches()
    if not matches:
        print("No purchase/refund pairs found.")
        return
    print(f"\nFound {len(matches)} likely purchase/refund pair(s):\n")
    for number, (purchase, refund) in enumerate(matches, start=1):
        print(f"Pair {number}  [{purchase.category}]")
        print(f"   purchase: {purchase}")
        print(f"   refund:   {refund}")
        print(f"   net: {format_currency(purchase.amount + refund.amount)}")


def search_by_date(tracker: BudgetTracker) -> None:
    if not tracker.transactions:
        print("No transactions yet.")
        return
    date = get_valid_date("Date to search (MM/DD/YYYY): ")
    found = tracker.find_transactions_by_date(date)
    if not found:
        print(f"No transactions on {date}.")
        return
    print(f"\n{len(found)} transaction(s) on {date}:")
    for transaction in found:
        print("  " + str(transaction))


def export_report(tracker: BudgetTracker) -> None:
    filename = input(f"Report filename (Enter for {DEFAULT_REPORT_FILE}): ").strip()
    if filename == "":
        filename = DEFAULT_REPORT_FILE
    tracker.export_report(filename)
    print(f"Report written to {filename}.")


def save_session(tracker: BudgetTracker) -> None:
    filename = input(f"Session filename (Enter for {DEFAULT_SESSION_FILE}): ").strip()
    if filename == "":
        filename = DEFAULT_SESSION_FILE
    tracker.save_session(filename)
    print(f"Saved {len(tracker.transactions)} transactions and "
          f"{len(tracker.budget_limits)} budget limits to {filename}.")


def load_session(tracker: BudgetTracker) -> None:
    filename = input(f"Session filename (Enter for {DEFAULT_SESSION_FILE}): ").strip()
    if filename == "":
        filename = DEFAULT_SESSION_FILE
    try:
        n_tx, n_budgets, errors = tracker.load_session(filename)
    except FileNotFoundError:
        print(f"  ! File '{filename}' not found.")
        return
    print(f"Session restored: {n_tx} transactions, {n_budgets} budget limits.")
    for error in errors:
        print(f"  ! Skipped - {error}")


# ---------------------------------------------------------------------------
# Main menu loop (indefinite while loop; if/elif dispatch)
# ---------------------------------------------------------------------------

def print_menu() -> None:
    print("\n========== FinTrack Menu ==========")
    print(" 1. Load transactions from file")
    print(" 2. View all transactions")
    print(" 3. Add a new transaction")
    print(" 4. Category summary (flags over-budget)")
    print(" 5. Monthly spending matrix")
    print(" 6. Set a budget limit")
    print(" 7. Find refund/purchase matches")
    print(" 8. Search for a transaction by date")
    print(" 9. Export report to file")
    print("10. Save session")
    print("11. Load session")
    print("12. Quit")


def main() -> None:
    tracker = BudgetTracker()
    print("Welcome to FinTrack - your personal budget tracker.")

    running = True
    while running:                      # runs until the user chooses Quit
        print_menu()
        choice = input("Choose an option (1-12): ").strip()

        if choice == "1":
            load_transactions(tracker)
        elif choice == "2":
            view_transactions(tracker)
        elif choice == "3":
            add_transaction(tracker)
        elif choice == "4":
            category_summary(tracker)
        elif choice == "5":
            monthly_matrix(tracker)
        elif choice == "6":
            set_budget_limit(tracker)
        elif choice == "7":
            refund_matches(tracker)
        elif choice == "8":
            search_by_date(tracker)
        elif choice == "9":
            export_report(tracker)
        elif choice == "10":
            save_session(tracker)
        elif choice == "11":
            load_session(tracker)
        elif choice == "12":
            print("Goodbye!")
            running = False
        else:
            print("  ! Invalid choice. Please type a number from 1 to 12.")


if __name__ == "__main__":
    main()
