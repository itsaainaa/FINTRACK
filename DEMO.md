# FinTrack Demo

Screenshots of the working program. Each one is captioned with what it proves.
(Replace each line below with your own screenshot, e.g. `![caption](screenshots/01_load.png)`.)

## 1. Loading data and viewing transactions
`[screenshot: console option 1, then option 2]`
**Caption:** Option 1 parses `transactions.txt` (37 transactions loaded). Option 2 shows them in an aligned table with the net total.

## 2. Category summary with an over-budget flag
`[screenshot: option 6 setting Groceries to 90, then option 4 for 04/2026]`
**Caption:** A $90 monthly limit is set on Groceries. The April summary shows $181.35 spent (202%) and prints `*** OVER BUDGET ***`.

## 3. Monthly spending matrix
`[screenshot: option 5]`
**Caption:** 2D table of categories (rows) by months Jan-Dec (columns). Negative values are money spent.

## 4. Two-pointer refund match
`[screenshot: option 7]`
**Caption:** Finds two real pairs: Textbook Store / Textbook Refund (-$120.00 / $120.00) and Shoe Store / Shoe Store Return (-$64.99 / $64.99).

## 5. Recursive date search
`[screenshot: option 8 with 01/22/2026, then a date with no results]`
**Caption:** Searching 01/22/2026 returns both transactions on that day. A date with no transactions reports none.

## 6. Save and load session
`[screenshot: option 10, quit and restart, option 11, then option 2 or 4]`
**Caption:** Transactions and the Groceries limit are saved, the program is restarted, and option 11 restores both.

## 7. Input validation (bonus)
`[screenshot: option 3 with a bad date and bad amount]`
**Caption:** Invalid input is rejected and re-prompted until valid.

## 8. Streamlit interface (optional)
`[screenshots: Dashboard, Categories & Budgets, Monthly Matrix, Refund Matches]`
**Caption:** The same features in the web interface at `localhost:8501`.

---

### Checklist while recording
- [ ] Terminal text is large enough to read in the screenshot
- [ ] Each of the six required features appears at least once
- [ ] The over-budget flag is visible (set Groceries to 90 first)
- [ ] The refund pairs and the 01/22/2026 search return real results
- [ ] The save is followed by a **successful load** of that same file
- [ ] Screenshots are saved in a `screenshots/` folder and committed to the repo
