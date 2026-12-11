# FinTrack Developer Journal

## Milestone 1 - Classes, file parsing, menu skeleton

### Entry 1 - `[DATE]` - The starter code would not run
**Challenge:** When I first opened the starter code, Python raised an `IndentationError`/`NameError`. `BudgetTracker` was defined twice, and several methods (`load_from_file`, `add_transaction`) sat outside the class at the left margin, so they were plain functions that expected a `self` they never got.

**What I tried / learned:** I read the traceback from the bottom up and found the first line it complained about. I realised a method only belongs to a class if it is indented under `class BudgetTracker:`. I tried just fixing the indentation, but then the menu code was also sitting in the middle of the file, outside any function, so it ran at import time.

**Resolution:** I kept a single `BudgetTracker` class, indented every method under it, and moved the menu into a `main()` function guarded by `if __name__ == "__main__":`. After that the program started and printed the menu.

### Entry 2 - `[DATE]` - Parsing a line by hand without the csv module
**Challenge:** The spec forbids the `csv` module, and my first loader crashed with `IndexError` on a blank line at the end of the file and `ValueError` on a line with a bad amount.

**What I tried / learned:** I first printed each `parts` list to see what `split(",")` really returned. A blank line gives `[""]`, so `parts[1]` doesn't exist. I learned to `strip()` the line first and skip it if empty, and to check `len(parts) == 4` before indexing. I also wrapped the `float()` conversion in `try/except ValueError`.

**Resolution:** I moved the parsing into `parse_transaction_line()`, which raises a clear `ValueError`. The loader catches it, skips that line, and reports the line number. All 37 sample lines load.

---

## Milestone 2 - Dictionaries, matrix, budget flags, recursive search

### Entry 3 - `[DATE]` - Category totals and "over budget" looked backwards
**Challenge:** Expenses are stored as negative numbers, so my first summary showed Groceries as `-$345.00` and `-345 > 90` was `False`, so nothing was ever flagged over budget.

**What I tried / learned:** I printed the dictionary from `category_totals()` and saw the sign problem. I decided to keep the stored amounts negative (that's what the data file uses) and flip the sign only when comparing to a limit and displaying "spent". I wrote `is_over_budget(spent, limit)` as its own small function so I could test it with known numbers.

**Resolution:** `spent = -total`, and the flag now triggers correctly. Setting Groceries to $90 flags April ($181.35).

### Entry 4 - `[DATE]` - Monthly matrix: wrong row and shifted months
**Challenge:** My first 2D list had every value in the wrong place: the January column held February's data.

**What I tried / learned:** I printed `matrix[i]` for one category and compared it by hand with the file. Month numbers run 1-12 but list indexes run 0-11, so I needed `month - 1`. I also had trouble getting the row for a category, until I built the sorted category list first and used `categories.index(category)`.

**Resolution:** `matrix[row][month - 1] += amount`. The matrix now matches my hand totals (for example January Groceries = -$158.57).

### Entry 5 - `[DATE]` - Recursive binary search missed the second transaction on a date
**Challenge:** 01/22/2026 has two transactions, but my binary search returned only one. A date typed as `1/22/2026` also never matched.

**What I tried / learned:** Binary search finds *a* match, not *all* matches. I fixed that by expanding left and right from the found index while the date still equals the target. For the second problem, comparing date strings is wrong because `"02/..."` sorts before `"12/..."` but `"01/22/2027"` sorts before `"12/01/2026"`. I now convert dates to `(year, month, day)` tuples and compare those.

**Resolution:** The recursion has two base cases (`low > high`, and a match) and calls itself on the left or right half. The search returns both transactions for 01/22/2026.

---

## Milestone 3 - Two-pointer, save/load, polish

### Entry 6 - `[DATE]` - Two-pointer refund matcher paired the wrong things
**Challenge:** My first version paired a $2100.00 paycheck with some other transaction instead of finding the refunds, and missed a pair when two expenses had the same amount.

**What I tried / learned:** I drew the sorted list on paper with `left` at the most negative value and `right` at the most positive. If the sum is below zero, `left` moves right; if above zero, `right` moves left. A sum near zero is a match. I then added a same-category check so unrelated deposits and payments don't pair up, and I use a tolerance of one cent because floats like `64.99` don't always add to exactly `0.0`.

**Resolution:** It now finds Textbook Store/Refund and Shoe Store/Return in one pass, with no nested loop.

### Entry 7 - `[DATE]` - Save/load lost my budget limits
**Challenge:** After saving and reloading, my transactions were back but the budget limits were gone, so the over-budget flag disappeared.

**What I tried / learned:** My save file only wrote transactions. I needed a format that could hold both kinds of record in one plain-text file, so I gave each line a prefix: `T|...` for a transaction and `B|...` for a budget limit. I used `|` instead of a comma because descriptions can contain commas.

**Resolution:** `save_session()` writes both kinds, and `load_session()` rebuilds the list and dictionary. I tested it by saving, restarting the program, loading, and checking the over-budget flag appeared again.

### Entry 8 - `[DATE]` - Getting Python and Streamlit running on Windows
**Challenge:** Running `python` printed "Python was not found; run without arguments to install from the Microsoft Store", and `streamlit` said it was not a recognised command.

**What I tried / learned:** I learned that Windows has an "App execution alias" that intercepts `python` when Python isn't on the PATH, and that console scripts installed with pip aren't always on the PATH either. Running `python --version` showed Python 3.14.7 was installed, and `python -m streamlit` works because it runs the module through Python itself instead of looking for a script.

**Resolution:** `python -m pip install -r requirements.txt` followed by `python -m streamlit run app.py`. I documented both commands in the README.

---

## Final notes

- **What I would improve:** delete/undo for transactions, case-insensitive categories, and partial-refund matching.
- **Biggest thing I learned:** printing the intermediate data (the `parts` list, the dictionary, one matrix row) found bugs faster than staring at the code.

<!-- Reminder: keep at least 6 entries, with real dates spread across the project timeline. -->
