"""
FinTrack - core logic (no UI, no csv module).

Classes:
    Transaction    - one financial record
    BudgetTracker  - holds all transactions + budget limits and the analysis methods

Session save-file format (plain text, one record per line):
    T|MM/DD/YYYY|description|category|amount      <- a transaction
    B|category|monthly_limit                       <- a budget limit
"""

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

INCOME_CATEGORY = "Income"


# ---------------------------------------------------------------------------
# Small helper functions (functions + conditionals + string formatting)
# ---------------------------------------------------------------------------

def parse_date(date: str) -> tuple:
    """Turn 'MM/DD/YYYY' into a sortable (year, month, day) tuple.
    Raises ValueError if the text is not a real date."""
    parts = date.strip().split("/")
    if len(parts) != 3:
        raise ValueError("Date must look like MM/DD/YYYY")
    month, day, year = parts
    if not (month.isdigit() and day.isdigit() and year.isdigit()) or len(year) != 4:
        raise ValueError("Date must look like MM/DD/YYYY")
    month, day, year = int(month), int(day), int(year)
    days_in_month = [31, 29 if _is_leap(year) else 28, 31, 30, 31, 30,
                     31, 31, 30, 31, 30, 31]
    if not 1 <= month <= 12:
        raise ValueError("Month must be 1-12")
    if not 1 <= day <= days_in_month[month - 1]:
        raise ValueError("Day is not valid for that month")
    return (year, month, day)


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def format_date(year: int, month: int, day: int) -> str:
    return f"{month:02d}/{day:02d}/{year:04d}"


def format_currency(amount: float) -> str:
    """-1234.5 -> '-$1,234.50'"""
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def categorize_amount(amount: float) -> str:
    """Classify a signed amount as money coming in or going out."""
    if amount > 0:
        return "Money In"
    elif amount < 0:
        return "Money Out"
    return "Zero"


def is_over_budget(spent: float, limit) -> bool:
    """True if a limit exists and the amount spent is above it."""
    if limit is None:
        return False
    return spent > limit


def percent_used(spent: float, limit) -> float:
    """Percentage of the budget used (0 if there is no limit)."""
    if limit is None or limit <= 0:
        return 0.0
    return spent / limit * 100


# ---------------------------------------------------------------------------
# Transaction
# ---------------------------------------------------------------------------

class Transaction:
    """Represents a single financial transaction."""

    def __init__(self, date: str, description: str, category: str, amount: float):
        self.date = date                # "MM/DD/YYYY"
        self.description = description
        self.category = category
        self.amount = amount

    @property
    def year(self) -> int:
        return parse_date(self.date)[0]

    @property
    def month(self) -> int:
        return parse_date(self.date)[1]

    def to_line(self) -> str:
        """Back into a data-file line."""
        return f"{self.date},{self.description},{self.category},{self.amount:.2f}"

    def __str__(self) -> str:
        return (f"{self.date:<12} | {self.description:<20} | "
                f"{self.category:<15} | {format_currency(self.amount):>12}")


def parse_transaction_line(line: str) -> Transaction:
    """Manually parse 'MM/DD/YYYY,description,category,amount' (no csv module).
    Raises ValueError on a malformed line."""
    parts = line.strip().split(",")
    if len(parts) != 4:
        raise ValueError(f"Expected 4 comma-separated fields, got {len(parts)}")
    date = parts[0].strip()
    description = parts[1].strip()
    category = parts[2].strip()
    amount = float(parts[3].strip())
    parse_date(date)                       # validates the date
    if description == "" or category == "":
        raise ValueError("Description and category cannot be empty")
    return Transaction(date, description, category, amount)


# ---------------------------------------------------------------------------
# BudgetTracker
# ---------------------------------------------------------------------------

class BudgetTracker:
    """Holds all transactions and budget limits."""

    def __init__(self):
        self.transactions = []      # list of Transaction
        self.budget_limits = {}     # category -> monthly limit

    # ---------- Loading / adding ----------

    def load_from_lines(self, lines) -> tuple:
        """Parse an iterable of text lines. Returns (loaded_count, error_list)."""
        loaded = 0
        errors = []
        number = 0
        for line in lines:
            number += 1
            line = line.strip()
            if line == "":
                continue
            try:
                self.transactions.append(parse_transaction_line(line))
                loaded += 1
            except ValueError as err:
                errors.append(f"Line {number}: {err}")
        return loaded, errors

    def load_from_file(self, filename: str) -> tuple:
        with open(filename, "r") as file:
            return self.load_from_lines(file.read().splitlines())

    def add_transaction(self, date: str, description: str, category: str,
                        amount: float) -> Transaction:
        """Validate, create and store a new Transaction."""
        parse_date(date)
        # commas would break the data-file format, so swap them for spaces
        description = description.replace(",", " ").replace("|", " ").strip()
        category = category.replace(",", " ").replace("|", " ").strip()
        if description == "" or category == "":
            raise ValueError("Description and category cannot be empty")
        transaction = Transaction(date, description, category, float(amount))
        self.transactions.append(transaction)
        return transaction

    # ---------- Views / filters ----------

    def sorted_by_date(self) -> list:
        """Return a sorted COPY (oldest first)."""
        return sorted(self.transactions, key=lambda t: parse_date(t.date))

    def periods(self) -> list:
        """Sorted list of (year, month) pairs present in the data."""
        seen = []
        for t in self.transactions:
            pair = parse_date(t.date)[:2]
            if pair not in seen:
                seen.append(pair)
        seen.sort()
        return seen

    def categories(self) -> list:
        """Sorted unique categories."""
        found = []
        for t in self.transactions:
            if t.category not in found:
                found.append(t.category)
        found.sort()
        return found

    def filter_transactions(self, year=None, month=None, category=None) -> list:
        result = []
        for t in self.transactions:
            y, m, _ = parse_date(t.date)
            if year is not None and y != year:
                continue
            if month is not None and m != month:
                continue
            if category is not None and t.category != category:
                continue
            result.append(t)
        return result

    # ---------- Category summary (dictionaries) ----------

    def category_totals(self, year=None, month=None) -> dict:
        """category -> net total (negative = money spent). Optional period filter."""
        totals = {}
        for t in self.filter_transactions(year, month):
            totals[t.category] = totals.get(t.category, 0.0) + t.amount
        return totals

    def set_budget_limit(self, category: str, limit: float) -> None:
        """Set/update the monthly budget limit for a category (<= 0 removes it)."""
        if limit <= 0:
            self.budget_limits.pop(category, None)
        else:
            self.budget_limits[category] = float(limit)

    def category_summary(self, year=None, month=None) -> list:
        """
        One row per expense category with spent / limit / % used / over-budget flag.
        For a specific month, 'spent' is that month's net spending.
        For all data, 'spent' is the AVERAGE monthly spending, because limits
        are monthly.
        """
        totals = self.category_totals(year, month)
        n_months = 1
        if month is None:
            # average over the months that actually have data (within the year, if given)
            in_scope = [p for p in self.periods() if year is None or p[0] == year]
            n_months = max(len(in_scope), 1)
        rows = []
        for category in sorted(set(totals) | set(self.budget_limits)):
            if category == INCOME_CATEGORY:
                continue
            spent = -totals.get(category, 0.0) / n_months
            limit = self.budget_limits.get(category)
            rows.append({
                "category": category,
                "spent": spent,
                "limit": limit,
                "percent": percent_used(spent, limit),
                "over": is_over_budget(spent, limit),
            })
        return rows

    # ---------- Monthly matrix (2D lists) ----------

    def build_monthly_matrix(self, year=None) -> tuple:
        """
        2D list: rows = sorted unique categories, columns = months 1-12.
        matrix[i][j] = net total for categories[i] in month j+1 (negative = spent).
        If year is given only that year is counted.
        """
        categories = self.categories()
        matrix = []
        for _ in range(len(categories)):
            matrix.append([0.0] * 12)
        for t in self.transactions:
            y, m, _ = parse_date(t.date)
            if year is not None and y != year:
                continue
            row = categories.index(t.category)
            matrix[row][m - 1] += t.amount
        return categories, matrix

    def format_monthly_matrix(self, year=None) -> str:
        """Aligned text table of the matrix (used by the report export)."""
        categories, matrix = self.build_monthly_matrix(year)
        header = f"{'Category':<15}"
        for name in MONTHS:
            header += f"{name:>10}"
        lines = [header, "-" * len(header)]
        for i in range(len(categories)):
            line = f"{categories[i]:<15}"
            for j in range(12):
                line += f"{matrix[i][j]:>10,.2f}"
            lines.append(line)
        return "\n".join(lines)

    # ---------- Two-pointer refund matching ----------

    def find_refund_matches(self, tolerance: float = 0.01) -> list:
        """
        Sort a COPY by amount, then walk two pointers inward from both ends.
        A purchase (negative) on the left and its refund (positive) on the right
        cancel out when their sum is ~0. Only pairs in the same category count,
        which avoids pairing e.g. a rent payment with an unrelated deposit.
        Returns a list of (purchase, refund) tuples.
        """
        ordered = sorted(self.transactions, key=lambda t: t.amount)
        matches = []
        left = 0
        right = len(ordered) - 1
        while left < right:
            total = ordered[left].amount + ordered[right].amount
            if abs(total) <= tolerance:
                if ordered[left].category == ordered[right].category:
                    matches.append((ordered[left], ordered[right]))
                    left += 1
                    right -= 1
                elif ordered[left + 1].amount == ordered[left].amount:
                    left += 1           # another equal purchase may match instead
                else:
                    right -= 1
            elif total < 0:
                left += 1               # too negative -> move to a smaller expense
            else:
                right -= 1              # too positive -> move to a smaller credit
        return matches

    # ---------- Recursive binary search by date ----------

    def find_transactions_by_date(self, target_date: str) -> list:
        """Sort a COPY by date, then recursively binary-search for target_date.
        Returns every Transaction on that date."""
        target = parse_date(target_date)
        ordered = self.sorted_by_date()
        index = self._binary_search(ordered, target, 0, len(ordered) - 1)
        if index == -1:
            return []
        # several transactions can share a date: expand outward from the hit
        start = index
        while start > 0 and parse_date(ordered[start - 1].date) == target:
            start -= 1
        end = index
        while end < len(ordered) - 1 and parse_date(ordered[end + 1].date) == target:
            end += 1
        return ordered[start:end + 1]

    def _binary_search(self, ordered: list, target: tuple, low: int, high: int) -> int:
        """Recursive binary search. Returns an index or -1."""
        if low > high:                                   # base case: not found
            return -1
        mid = (low + high) // 2
        mid_key = parse_date(ordered[mid].date)
        if mid_key == target:                            # base case: found
            return mid
        elif target < mid_key:
            return self._binary_search(ordered, target, low, mid - 1)
        else:
            return self._binary_search(ordered, target, mid + 1, high)

    # ---------- Export / save / load ----------

    def build_report(self, year=None, month=None) -> str:
        """Text report: category summary + monthly matrix."""
        lines = ["=" * 60, "FINTRACK REPORT", "=" * 60, "", "CATEGORY SUMMARY"]
        scope = "average per month" if month is None else f"{MONTHS[month - 1]}"
        lines.append(f"(spending shown: {scope})")
        lines.append(f"{'Category':<15}{'Spent':>12}{'Limit':>12}{'Used':>8}  Flag")
        lines.append("-" * 60)
        for row in self.category_summary(year, month):
            limit = format_currency(row["limit"]) if row["limit"] is not None else "-"
            used = f"{row['percent']:.0f}%" if row["limit"] is not None else "-"
            flag = "*** OVER BUDGET ***" if row["over"] else ""
            lines.append(f"{row['category']:<15}{format_currency(row['spent']):>12}"
                         f"{limit:>12}{used:>8}  {flag}")
        lines += ["", "MONTHLY MATRIX (net totals; negative = spent)", ""]
        lines.append(self.format_monthly_matrix(year))
        return "\n".join(lines) + "\n"

    def export_report(self, filename: str, year=None, month=None) -> None:
        with open(filename, "w") as file:
            file.write(self.build_report(year, month))

    def session_text(self) -> str:
        lines = []
        for t in self.transactions:
            lines.append(f"T|{t.date}|{t.description}|{t.category}|{t.amount:.2f}")
        for category in sorted(self.budget_limits):
            lines.append(f"B|{category}|{self.budget_limits[category]:.2f}")
        return "\n".join(lines) + "\n"

    def save_session(self, filename: str) -> None:
        with open(filename, "w") as file:
            file.write(self.session_text())

    def load_session_text(self, text: str) -> tuple:
        """Replace current state with a saved session. Returns (n_tx, n_budgets, errors)."""
        transactions = []
        limits = {}
        errors = []
        number = 0
        for line in text.splitlines():
            number += 1
            line = line.strip()
            if line == "":
                continue
            parts = line.split("|")
            try:
                if parts[0] == "T" and len(parts) == 5:
                    parse_date(parts[1])
                    transactions.append(
                        Transaction(parts[1], parts[2], parts[3], float(parts[4])))
                elif parts[0] == "B" and len(parts) == 3:
                    limits[parts[1]] = float(parts[2])
                else:
                    raise ValueError("unrecognised record")
            except ValueError as err:
                errors.append(f"Line {number}: {err}")
        self.transactions = transactions
        self.budget_limits = limits
        return len(transactions), len(limits), errors

    def load_session(self, filename: str) -> tuple:
        with open(filename, "r") as file:
            return self.load_session_text(file.read())
