# FinTrack - Personal Budget & Expense Tracker

FinTrack is a personal finance tracker written in Python. It reads a transaction history from a text file, totals spending per category, checks it against monthly budget limits, builds a categories-by-months spending table, finds purchases that were later refunded, searches transactions by date, and saves/exports your work.

It comes in two forms that share the same logic (`fintrack.py`):

| Program | How to run | Purpose |
|---|---|---|
| **Console app** (`main.py`) | `python main.py` | The required menu-driven program (12 options, `while` loop) |
| **Streamlit web app** (`app.py`) | `python -m streamlit run app.py` | Optional bonus: the same features with charts and a nicer interface |

## Project files

| File | What it is |
|---|---|
| `fintrack.py` | `Transaction` and `BudgetTracker` classes plus all the logic |
| `main.py` | Console menu loop and input prompts |
| `app.py` | Streamlit web interface (optional) |
| `transactions.txt` | Starting data (37 sample transactions, Jan-Apr 2026) |
| `requirements.txt` | Packages for the Streamlit app only (the console app needs none) |
| `JOURNAL.md` | Developer journal |
| `DEMO.md` | Demo screenshots with captions |

## Setup and run

You need Python 3.9 or newer. The console app uses only the standard library, so there is nothing to install for it.

```bash
# Console app
python main.py

# Streamlit app (optional)
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Run both from the project folder so `transactions.txt` is found. On Windows, if `python` is not recognised, try `py` instead.

## Command list (console menu)

| # | Option | What it does |
|---|---|---|
| 1 | Load transactions from file | Parses `transactions.txt` (or a filename you type) into `Transaction` objects and appends them to the tracker |
| 2 | View all transactions | Prints an aligned table and the net total |
| 3 | Add a new transaction | Asks for date, description, category and amount; re-prompts until the date and amount are valid |
| 4 | Category summary | Total spent per category, percent of budget used, and `*** OVER BUDGET ***` for any category over its limit. Enter a month (`MM/YYYY`) or press Enter for the all-time monthly average |
| 5 | Monthly spending matrix | 2D table: rows are categories, columns are Jan-Dec, cells are net totals |
| 6 | Set a budget limit | Sets or updates a category's monthly limit (0 removes it) |
| 7 | Find refund/purchase matches | Two-pointer search for a purchase and refund that cancel out |
| 8 | Search for a transaction by date | Recursive binary search; shows every transaction on that date |
| 9 | Export report to file | Writes the category summary and monthly matrix to `fintrack_report.txt` |
| 10 | Save session | Saves all transactions and budget limits to `fintrack_session.txt` |
| 11 | Load session | Restores a saved session, replacing what is in memory |
| 12 | Quit | Ends the program |

The Streamlit app has one tab for each of these features, plus a dashboard.

## Data file format

`transactions.txt` has one transaction per line, comma-separated:

```
MM/DD/YYYY,description,category,amount
01/05/2026,Grocery Mart,Groceries,-86.47
01/03/2026,Paycheck,Income,2100.00
```

- `amount` is **negative** for an expense and **positive** for income or a refund.
- Lines do not have to be sorted; the program sorts when a feature needs it.
- Income is recognised by the category name `Income`.
- Lines are parsed by hand with `split()` and `strip()`. The `csv` module is not used.
- A bad line (wrong number of fields, invalid date, non-numeric amount) is skipped and reported; the rest still load.

### Session file format

```
T|MM/DD/YYYY|description|category|amount     <- a transaction
B|category|monthly_limit                      <- a budget limit
```

## How each required concept is used

| Concept | Where |
|---|---|
| Variables, expressions, statements | Totals, percent of budget used, currency formatting (`percent_used`, `format_currency`) |
| Functions and conditionals | `categorize_amount()`, `is_over_budget()`, input validation, `if/elif` menu dispatch in `main.py` |
| Definite iteration (`for`/`range`) | Building the 12-month matrix; printing the summary table |
| Indefinite iteration (`while`) | The main menu loop; re-prompt loops (`get_valid_amount`, `get_valid_date`) |
| Strings | `parse_transaction_line()` with `split`/`strip`; date and currency formatting |
| Lists | `BudgetTracker.transactions`; filtering and sorting by date/amount |
| Two-pointer technique | `find_refund_matches()` - one pointer at each end of the amount-sorted list |
| Dictionaries | `category_totals()` and `budget_limits` |
| Two-dimensional lists | `build_monthly_matrix()` - categories x 12 months |
| Recursion | `_binary_search()` called by `find_transactions_by_date()` |
| Files | Reading the data file, `export_report()`, `save_session()` / `load_session()` |
| Classes | `Transaction` (with `to_line()` and `__str__`) and `BudgetTracker` |

## Known issues and limitations

- **Loading appends.** Loading `transactions.txt` twice duplicates every transaction. Use option 11 (load session) to *replace* the current data.
- **Refund matching is conservative.** It pairs a purchase and a refund only if they are in the **same category** and their amounts cancel to within one cent. Partial refunds are not matched.
- **Averages for all-time summaries.** Budget limits are monthly, so the all-time summary shows the average per month that has data, not the total. Pick a single month for exact figures.
- **Categories are case-sensitive.** `groceries` and `Groceries` are separate categories.
- **Commas and `|` in text are replaced with spaces** when you add a transaction, so they can't corrupt the data file.
- **Wide matrix.** The 12-month table is about 135 characters wide; widen your terminal if it wraps.
- **No undo / delete** for transactions; restart and load a saved session to go back.
- **Streamlit data is per browser session.** Refreshing the page resets it to `transactions.txt`; use Save session first.
- Only plain-text files are supported; there is no encryption or multi-user support.
