"""
FinTrack - Streamlit front end.
Run with:  streamlit run app.py
"""
import os
import datetime

import altair as alt
import pandas as pd
import streamlit as st

from fintrack import (
    BudgetTracker, MONTHS, INCOME_CATEGORY,
    format_currency, format_date, parse_date, categorize_amount,
)

DEFAULT_FILE = "transactions.txt"
SESSION_FILE = "fintrack_session.txt"
REPORT_FILE = "fintrack_report.txt"

ACCENT = "#6C63FF"
GOOD = "#16A34A"
BAD = "#EF4444"

st.set_page_config(page_title="FinTrack", page_icon="💸", layout="wide")

# ------------------------------------------------------------------ styling
st.markdown(f"""
<style>
.block-container {{ padding-top: 1.5rem; max-width: 1250px; }}
.hero {{
    background: linear-gradient(120deg, #6C63FF 0%, #8E7CFF 45%, #38BDF8 100%);
    padding: 1.6rem 2rem; border-radius: 18px; color: white; margin-bottom: 1.2rem;
    box-shadow: 0 10px 30px rgba(108,99,255,.25);
}}
.hero h1 {{ margin: 0; font-size: 2.1rem; color: white; }}
.hero p  {{ margin: .3rem 0 0 0; opacity: .92; }}
.card {{
    background: rgba(128,128,128,.08); border: 1px solid rgba(128,128,128,.18);
    border-radius: 16px; padding: 1rem 1.2rem; height: 100%;
}}
.card .label {{ font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; opacity: .7; }}
.card .value {{ font-size: 1.7rem; font-weight: 700; margin-top: .2rem; }}
.card .sub   {{ font-size: .8rem; opacity: .65; }}
.pos {{ color: {GOOD}; }} .neg {{ color: {BAD}; }}
.badge-over {{ background:{BAD}; color:white; padding:2px 10px; border-radius:999px;
               font-size:.75rem; font-weight:700; }}
.badge-ok   {{ background:{GOOD}; color:white; padding:2px 10px; border-radius:999px;
               font-size:.75rem; font-weight:700; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; }}
</style>
""", unsafe_allow_html=True)


def card(label, value, sub="", css=""):
    return (f'<div class="card"><div class="label">{label}</div>'
            f'<div class="value {css}">{value}</div><div class="sub">{sub}</div></div>')


# ------------------------------------------------------------------ state
if "tracker" not in st.session_state:
    tracker = BudgetTracker()
    st.session_state.messages = []
    if os.path.exists(DEFAULT_FILE):
        count, errs = tracker.load_from_file(DEFAULT_FILE)
        st.session_state.messages.append(("success", f"Loaded {count} transactions from {DEFAULT_FILE}."))
        for e in errs:
            st.session_state.messages.append(("warning", e))
    st.session_state.tracker = tracker

tracker: BudgetTracker = st.session_state.tracker


def flash(kind, text):
    st.session_state.messages.append((kind, text))


def show_flash():
    for kind, text in st.session_state.messages:
        getattr(st, kind)(text)
    st.session_state.messages = []


def tx_dataframe(transactions) -> pd.DataFrame:
    return pd.DataFrame({
        "Date": [t.date for t in transactions],
        "Description": [t.description for t in transactions],
        "Category": [t.category for t in transactions],
        "Amount": [t.amount for t in transactions],
        "Type": [categorize_amount(t.amount) for t in transactions],
    })


def money_style(df, cols):
    return df.style.format({c: "${:,.2f}" for c in cols})


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("## 💸 FinTrack")
    st.caption("Personal budget & expense tracker")

    periods = tracker.periods()
    labels = ["All time"] + [f"{MONTHS[m - 1]} {y}" for (y, m) in periods]
    choice = st.selectbox("📅 Period", labels, index=0,
                          help="Applies to the dashboard, summary and budgets.")
    if choice == "All time":
        sel_year, sel_month = None, None
    else:
        sel_year, sel_month = periods[labels.index(choice) - 1]

    st.divider()
    st.markdown("#### 📂 Load data")
    uploaded = st.file_uploader("Transactions file (.txt)", type=["txt"], key="tx_upload")
    if uploaded is not None and st.button("Load uploaded file", width="stretch"):
        text = uploaded.getvalue().decode("utf-8", errors="replace")
        count, errs = tracker.load_from_lines(text.splitlines())
        flash("success", f"Loaded {count} transactions from {uploaded.name}.")
        for e in errs:
            flash("warning", f"{uploaded.name} - {e}")
        st.rerun()
    if st.button("Reload default transactions.txt", width="stretch"):
        if os.path.exists(DEFAULT_FILE):
            count, errs = tracker.load_from_file(DEFAULT_FILE)
            flash("success", f"Loaded {count} more transactions from {DEFAULT_FILE}.")
            for e in errs:
                flash("warning", e)
        else:
            flash("error", f"{DEFAULT_FILE} not found next to app.py.")
        st.rerun()
    st.caption("Loading appends to the current list.")

    st.divider()
    st.metric("Transactions stored", len(tracker.transactions))
    st.metric("Budgets set", len(tracker.budget_limits))

# ------------------------------------------------------------------ header
st.markdown("""
<div class="hero"><h1>💸 FinTrack</h1>
<p>See where your money goes, stay inside your budgets, and catch refunds automatically.</p></div>
""", unsafe_allow_html=True)
show_flash()

tabs = st.tabs(["📊 Dashboard", "🧾 Transactions", "➕ Add", "🏷️ Categories & Budgets",
                "🗓️ Monthly Matrix", "🔁 Refund Matches", "🔎 Date Search", "💾 Reports & Sessions"])

period_txs = tracker.filter_transactions(sel_year, sel_month)

# ------------------------------------------------------------------ dashboard
with tabs[0]:
    if not tracker.transactions:
        st.info("No data yet. Load a file from the sidebar or add a transaction.")
    else:
        income = sum(t.amount for t in period_txs if t.category == INCOME_CATEGORY)
        spent = -sum(t.amount for t in period_txs if t.category != INCOME_CATEGORY)
        net = income - spent
        rate = (net / income * 100) if income > 0 else 0.0

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(card("Income", format_currency(income), choice, "pos"), unsafe_allow_html=True)
        c2.markdown(card("Net spending", format_currency(spent), "refunds already deducted", "neg"),
                    unsafe_allow_html=True)
        c3.markdown(card("Saved", format_currency(net), choice, "pos" if net >= 0 else "neg"),
                    unsafe_allow_html=True)
        c4.markdown(card("Savings rate", f"{rate:.1f}%", "of income kept"), unsafe_allow_html=True)
        st.write("")

        left, right = st.columns(2)
        with left:
            st.subheader("Spending by category")
            totals = tracker.category_totals(sel_year, sel_month)
            cat_rows = [{"Category": c, "Spent": -v} for c, v in totals.items()
                        if c != INCOME_CATEGORY and -v > 0]
            if cat_rows:
                df = pd.DataFrame(cat_rows).sort_values("Spent", ascending=False)
                chart = alt.Chart(df).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6,
                                               color=ACCENT).encode(
                    x=alt.X("Spent:Q", title="Spent ($)"),
                    y=alt.Y("Category:N", sort="-x", title=None),
                    tooltip=["Category", alt.Tooltip("Spent:Q", format="$,.2f")],
                ).properties(height=300)
                st.altair_chart(chart, width="stretch")
            else:
                st.caption("No spending in this period.")
        with right:
            st.subheader("Income vs spending by month")
            rows = []
            for (y, m) in tracker.periods():
                txs = tracker.filter_transactions(y, m)
                rows.append({"Month": f"{MONTHS[m - 1]} {y}", "Order": y * 12 + m, "Kind": "Income",
                             "Amount": sum(t.amount for t in txs if t.category == INCOME_CATEGORY)})
                rows.append({"Month": f"{MONTHS[m - 1]} {y}", "Order": y * 12 + m, "Kind": "Spending",
                             "Amount": -sum(t.amount for t in txs if t.category != INCOME_CATEGORY)})
            df = pd.DataFrame(rows)
            chart = alt.Chart(df).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                x=alt.X("Month:N", sort=alt.SortField("Order"), title=None),
                y=alt.Y("Amount:Q", title="$"),
                xOffset="Kind:N",
                color=alt.Color("Kind:N", scale=alt.Scale(domain=["Income", "Spending"],
                                                          range=[GOOD, BAD]), legend=alt.Legend(orient="top")),
                tooltip=["Month", "Kind", alt.Tooltip("Amount:Q", format="$,.2f")],
            ).properties(height=300)
            st.altair_chart(chart, width="stretch")

        over = [r for r in tracker.category_summary(sel_year, sel_month) if r["over"]]
        if over:
            st.error("🚨 Over budget: " + ", ".join(
                f"**{r['category']}** ({format_currency(r['spent'])} of {format_currency(r['limit'])})"
                for r in over))
        elif tracker.budget_limits:
            st.success("✅ All budgets are on track for this period.")
        else:
            st.info("Tip: set monthly limits in the **Categories & Budgets** tab to get alerts.")

# ------------------------------------------------------------------ transactions
with tabs[1]:
    st.subheader("All transactions")
    if not tracker.transactions:
        st.info("No transactions found.")
    else:
        f1, f2, f3 = st.columns([2, 2, 2])
        cat_filter = f1.multiselect("Category", tracker.categories())
        text_filter = f2.text_input("Search description").strip().lower()
        sort_by = f3.selectbox("Sort by", ["Date (newest)", "Date (oldest)",
                                           "Amount (high → low)", "Amount (low → high)"])
        shown = list(period_txs)
        if cat_filter:
            shown = [t for t in shown if t.category in cat_filter]
        if text_filter:
            shown = [t for t in shown if text_filter in t.description.lower()]
        if sort_by.startswith("Date"):
            shown = sorted(shown, key=lambda t: parse_date(t.date), reverse=sort_by.endswith("(newest)"))
        else:
            shown = sorted(shown, key=lambda t: t.amount, reverse=sort_by.startswith("Amount (high"))
        df = tx_dataframe(shown)
        st.dataframe(money_style(df, ["Amount"]), width="stretch", hide_index=True, height=420)
        st.caption(f"Showing {len(shown)} of {len(tracker.transactions)} transactions "
                   f"(period: {choice}). Net of shown rows: {format_currency(sum(t.amount for t in shown))}")

# ------------------------------------------------------------------ add
with tabs[2]:
    st.subheader("Add a new transaction")
    with st.form("add_form", clear_on_submit=True):
        a1, a2 = st.columns(2)
        date_val = a1.date_input("Date", value=datetime.date.today())
        kind = a2.radio("Type", ["Expense", "Income", "Refund"], horizontal=True)
        b1, b2 = st.columns(2)
        desc = b1.text_input("Description", placeholder="e.g. Coffee shop")
        amount = b2.number_input("Amount ($, enter a positive number)", min_value=0.0,
                                 step=0.01, format="%.2f")
        existing = tracker.categories()
        d1, d2 = st.columns(2)
        cat_pick = d1.selectbox("Category", existing if existing else ["Groceries"])
        cat_new = d2.text_input("…or type a new category", placeholder="leave blank to use the one on the left")
        submitted = st.form_submit_button("Add transaction", type="primary", width="stretch")

    if submitted:
        category = cat_new.strip() or cat_pick
        if kind == "Income":
            category = INCOME_CATEGORY if not cat_new.strip() else category
        if desc.strip() == "":
            st.error("Please enter a description.")
        elif amount <= 0:
            st.error("Amount must be greater than 0.")
        else:
            signed = -amount if kind == "Expense" else amount
            try:
                tracker.add_transaction(format_date(date_val.year, date_val.month, date_val.day),
                                        desc, category, signed)
                st.success(f"Added: {desc.strip()} ({format_currency(signed)}) in {category}. "
                           "Check the Transactions tab.")
            except ValueError as err:
                st.error(str(err))

# ------------------------------------------------------------------ categories & budgets
with tabs[3]:
    st.subheader(f"Category summary - {choice}")
    if choice == "All time":
        st.caption("For all time, spending is shown as the **average per month** so it can be "
                   "compared with monthly limits. Pick a single month in the sidebar for exact amounts.")
    rows = tracker.category_summary(sel_year, sel_month)
    if not rows:
        st.info("No expense categories yet.")
    for row in rows:
        c1, c2, c3 = st.columns([2, 4, 2])
        c1.markdown(f"**{row['category']}**")
        if row["limit"] is not None:
            c2.progress(min(row["percent"] / 100, 1.0),
                        text=f"{format_currency(row['spent'])} of {format_currency(row['limit'])} "
                             f"({row['percent']:.0f}%)")
            badge = ('<span class="badge-over">*** OVER BUDGET ***</span>' if row["over"]
                     else '<span class="badge-ok">ON TRACK</span>')
            c3.markdown(badge, unsafe_allow_html=True)
        else:
            c2.caption(f"{format_currency(row['spent'])}  ·  no limit set")

    st.divider()
    st.subheader("Set a budget limit")
    with st.form("budget_form"):
        expense_cats = [c for c in tracker.categories() if c != INCOME_CATEGORY]
        g1, g2 = st.columns(2)
        b_cat = g1.selectbox("Category", expense_cats if expense_cats else ["(no categories yet)"])
        b_limit = g2.number_input("Monthly limit ($) - set 0 to remove", min_value=0.0,
                                  step=10.0, format="%.2f",
                                  value=float(tracker.budget_limits.get(b_cat, 0.0)))
        saved = st.form_submit_button("Save limit", type="primary")
    if saved and expense_cats:
        tracker.set_budget_limit(b_cat, b_limit)
        st.success(f"Limit for {b_cat}: {format_currency(b_limit)}" if b_limit > 0
                   else f"Removed limit for {b_cat}.")
        st.rerun()
    if tracker.budget_limits:
        st.caption("Current limits: " + "  ·  ".join(
            f"{c}: {format_currency(v)}" for c, v in sorted(tracker.budget_limits.items())))

# ------------------------------------------------------------------ matrix
with tabs[4]:
    st.subheader("Monthly matrix (categories × months)")
    years = sorted({y for (y, _m) in tracker.periods()})
    year_choice = st.selectbox("Year", ["All years"] + [str(y) for y in years])
    m_year = None if year_choice == "All years" else int(year_choice)
    cats, matrix = tracker.build_monthly_matrix(m_year)
    if not cats:
        st.info("No data yet.")
    else:
        df = pd.DataFrame(matrix, index=cats, columns=MONTHS)
        st.dataframe(df.style.format("{:,.2f}"), width="stretch")
        st.caption("Net totals per cell - negative numbers are money spent.")
        heat = []
        for i, c in enumerate(cats):
            if c == INCOME_CATEGORY:
                continue
            for j, m in enumerate(MONTHS):
                heat.append({"Category": c, "Month": m, "Spent": -matrix[i][j]})
        if heat:
            hdf = pd.DataFrame(heat)
            base = alt.Chart(hdf).encode(
                x=alt.X("Month:N", sort=MONTHS, title=None),
                y=alt.Y("Category:N", title=None))
            rect = base.mark_rect(cornerRadius=4).encode(
                color=alt.Color("Spent:Q", scale=alt.Scale(scheme="purples"), title="Spent ($)"),
                tooltip=["Category", "Month", alt.Tooltip("Spent:Q", format="$,.2f")])
            st.altair_chart(rect.properties(height=300), width="stretch")

# ------------------------------------------------------------------ refunds
with tabs[5]:
    st.subheader("Refund / purchase matches")
    st.caption("Uses the two-pointer technique on the amount-sorted list to find a purchase and "
               "a refund (same category) that cancel out to ~$0.")
    matches = tracker.find_refund_matches()
    if not matches:
        st.info("No purchase/refund pairs found.")
    for purchase, refund in matches:
        st.markdown(
            f'<div class="card">🛍️ <b>{purchase.description}</b> &nbsp;{purchase.date} &nbsp;'
            f'<span class="neg">{format_currency(purchase.amount)}</span><br>'
            f'↩️ <b>{refund.description}</b> &nbsp;{refund.date} &nbsp;'
            f'<span class="pos">{format_currency(refund.amount)}</span><br>'
            f'<span class="sub">Category: {purchase.category} · Net: '
            f'{format_currency(purchase.amount + refund.amount)}</span></div>',
            unsafe_allow_html=True)
        st.write("")
    if matches:
        st.success(f"{len(matches)} likely purchase/refund pair(s) found.")

# ------------------------------------------------------------------ date search
with tabs[6]:
    st.subheader("Search by date")
    st.caption("Sorts a copy by date and runs a recursive binary search.")
    default_day = datetime.date(2026, 1, 22)
    if tracker.transactions:
        y, m, d = parse_date(tracker.sorted_by_date()[0].date)
        default_day = datetime.date(y, m, d)
    day = st.date_input("Date to look up", value=default_day, key="search_day")
    found = tracker.find_transactions_by_date(format_date(day.year, day.month, day.day))
    if found:
        st.success(f"Found {len(found)} transaction(s) on {day.strftime('%m/%d/%Y')}.")
        st.dataframe(money_style(tx_dataframe(found), ["Amount"]), width="stretch",
                     hide_index=True)
    else:
        st.warning(f"No transactions on {day.strftime('%m/%d/%Y')}.")

# ------------------------------------------------------------------ reports & sessions
with tabs[7]:
    r1, r2 = st.columns(2)
    with r1:
        st.subheader("📄 Export report")
        report_text = tracker.build_report(sel_year, sel_month)
        with st.expander("Preview report"):
            st.code(report_text, language="text")
        if st.button("Write report to file", width="stretch"):
            tracker.export_report(REPORT_FILE, sel_year, sel_month)
            st.success(f"Saved {REPORT_FILE} in the app folder.")
        st.download_button("Download report (.txt)", report_text, file_name=REPORT_FILE,
                           width="stretch")
    with r2:
        st.subheader("💾 Save / load session")
        st.caption("A session stores all transactions **and** budget limits.")
        if st.button("Save session to file", width="stretch"):
            tracker.save_session(SESSION_FILE)
            st.success(f"Saved {SESSION_FILE} in the app folder.")
        st.download_button("Download session (.txt)", tracker.session_text(),
                           file_name=SESSION_FILE, width="stretch")
        if os.path.exists(SESSION_FILE):
            if st.button(f"Load {SESSION_FILE}", width="stretch"):
                n_tx, n_b, errs = tracker.load_session(SESSION_FILE)
                flash("success", f"Session loaded: {n_tx} transactions, {n_b} budgets.")
                for e in errs:
                    flash("warning", e)
                st.rerun()
        up = st.file_uploader("…or upload a session file", type=["txt"], key="sess_upload")
        if up is not None and st.button("Load uploaded session", width="stretch"):
            n_tx, n_b, errs = tracker.load_session_text(up.getvalue().decode("utf-8", errors="replace"))
            flash("success", f"Session loaded: {n_tx} transactions, {n_b} budgets.")
            for e in errs:
                flash("warning", e)
            st.rerun()
