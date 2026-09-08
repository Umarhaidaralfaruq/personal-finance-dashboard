import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from datetime import date

# =========================================================
# CONFIG
# =========================================================

st.set_page_config(
    page_title="Personal Finance",
    page_icon="💰",
    layout="wide",
)

DATA_DIR = Path("data")
TRANSACTION_FILE = DATA_DIR / "transactions.csv"
GOAL_FILE = DATA_DIR / "goals.csv"

DATA_DIR.mkdir(exist_ok=True)


# =========================================================
# HELPER
# =========================================================

def rupiah(value):
    """Format angka menjadi Rupiah."""
    return f"Rp {value:,.0f}".replace(",", ".")


def load_transactions():
    """Load transaction data."""
    if not TRANSACTION_FILE.exists():
        return pd.DataFrame(
            columns=[
                "date",
                "type",
                "category",
                "description",
                "amount",
                "account",
            ]
        )

    df = pd.read_csv(TRANSACTION_FILE)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="coerce"
    ).fillna(0)

    df["type"] = df["type"].str.title()

    return df.dropna(subset=["date"])


def load_goals():
    """Load financial goals."""
    if not GOAL_FILE.exists():
        return pd.DataFrame(
            columns=[
                "goal",
                "target",
                "current",
            ]
        )

    df = pd.read_csv(GOAL_FILE)

    df["target"] = pd.to_numeric(
        df["target"],
        errors="coerce"
    ).fillna(0)

    df["current"] = pd.to_numeric(
        df["current"],
        errors="coerce"
    ).fillna(0)

    return df


def save_transaction(transaction):
    """Append new transaction to CSV."""

    header = not TRANSACTION_FILE.exists()

    transaction.to_csv(
        TRANSACTION_FILE,
        mode="a",
        header=header,
        index=False,
    )


# =========================================================
# LOAD DATA
# =========================================================

df = load_transactions()
goals = load_goals()


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("💰 Personal Finance")

st.sidebar.markdown("---")

st.sidebar.subheader("Filter")

if not df.empty:

    min_date = df["date"].min().date()
    max_date = df["date"].max().date()

    date_range = st.sidebar.date_input(
        "Periode",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if len(date_range) == 2:

        start_date, end_date = date_range

        filtered = df[
            (df["date"].dt.date >= start_date)
            & (df["date"].dt.date <= end_date)
        ].copy()

    else:
        filtered = df.copy()

else:

    filtered = df.copy()


# =========================================================
# CALCULATIONS
# =========================================================

income = filtered.loc[
    filtered["type"] == "Income",
    "amount"
].sum()

expense = filtered.loc[
    filtered["type"] == "Expense",
    "amount"
].sum()

saving = income - expense

if income > 0:
    saving_rate = saving / income * 100
else:
    saving_rate = 0


# Total balance from all transactions
total_income = df.loc[
    df["type"] == "Income",
    "amount"
].sum()

total_expense = df.loc[
    df["type"] == "Expense",
    "amount"
].sum()

balance = total_income - total_expense


# =========================================================
# HEADER
# =========================================================

st.title("💰 Personal Finance Dashboard")

st.caption(
    "Track your money • Understand your spending • Reach your goals"
)

st.markdown("---")


# =========================================================
# KPI CARDS
# =========================================================

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Current Balance",
        rupiah(balance),
    )

with col2:
    st.metric(
        "Income",
        rupiah(income),
    )

with col3:
    st.metric(
        "Expense",
        rupiah(expense),
    )

with col4:
    st.metric(
        "Saving",
        rupiah(saving),
        f"{saving_rate:.1f}% saving rate",
    )


# =========================================================
# CASHFLOW
# =========================================================

st.markdown("---")

left, right = st.columns([2, 1])

with left:

    st.subheader("📈 Cashflow")

    if not filtered.empty:

        monthly = (
            filtered
            .assign(
                month=filtered["date"]
                .dt
                .to_period("M")
                .astype(str)
            )
            .groupby(
                ["month", "type"],
                as_index=False
            )["amount"]
            .sum()
        )

        fig = px.bar(
            monthly,
            x="month",
            y="amount",
            color="type",
            barmode="group",
            labels={
                "month": "",
                "amount": "Amount",
                "type": "",
            },
        )

        fig.update_layout(
            height=380,
            margin=dict(
                l=10,
                r=10,
                t=30,
                b=10,
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    else:

        st.info(
            "Belum ada data transaksi."
        )


# =========================================================
# GOALS
# =========================================================

with right:

    st.subheader("🎯 Financial Goals")

    if not goals.empty:

        for _, goal in goals.iterrows():

            target = goal["target"]
            current = goal["current"]

            if target > 0:
                progress = min(
                    current / target,
                    1
                )
            else:
                progress = 0

            st.write(
                f"**{goal['goal']}**"
            )

            st.progress(progress)

            st.caption(
                f"{rupiah(current)} / "
                f"{rupiah(target)} "
                f"({progress * 100:.1f}%)"
            )

    else:

        st.info(
            "Belum ada financial goal."
        )


# =========================================================
# EXPENSE ANALYSIS
# =========================================================

st.markdown("---")

left, right = st.columns(2)

expenses = filtered[
    filtered["type"] == "Expense"
].copy()


# =========================================================
# EXPENSE BY CATEGORY
# =========================================================

with left:

    st.subheader("🍽️ Expense by Category")

    if not expenses.empty:

        category_data = (
            expenses
            .groupby(
                "category",
                as_index=False
            )["amount"]
            .sum()
            .sort_values(
                "amount",
                ascending=False
            )
        )

        fig = px.pie(
            category_data,
            names="category",
            values="amount",
            hole=0.45,
        )

        fig.update_layout(
            height=380,
            margin=dict(
                l=10,
                r=10,
                t=30,
                b=10,
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    else:

        st.info(
            "Belum ada expense."
        )


# =========================================================
# SPENDING TREND
# =========================================================

with right:

    st.subheader("📊 Spending Trend")

    if not expenses.empty:

        monthly_expense = (
            expenses
            .assign(
                month=expenses["date"]
                .dt
                .to_period("M")
                .astype(str)
            )
            .groupby(
                "month",
                as_index=False
            )["amount"]
            .sum()
        )

        fig = px.line(
            monthly_expense,
            x="month",
            y="amount",
            markers=True,
            labels={
                "month": "",
                "amount": "Expense",
            },
        )

        fig.update_layout(
            height=380,
            margin=dict(
                l=10,
                r=10,
                t=30,
                b=10,
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    else:

        st.info(
            "Belum ada expense."
        )


# =========================================================
# TRANSACTION HISTORY
# =========================================================

st.markdown("---")

st.subheader("🧾 Transaction History")

if not filtered.empty:

    transaction_view = (
        filtered
        .sort_values(
            "date",
            ascending=False
        )
        .copy()
    )

    transaction_view["date"] = (
        transaction_view["date"]
        .dt
        .strftime("%d %b %Y")
    )

    transaction_view["amount"] = (
        transaction_view["amount"]
        .map(rupiah)
    )

    st.dataframe(
        transaction_view[
            [
                "date",
                "type",
                "category",
                "description",
                "amount",
                "account",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

else:

    st.info(
        "Belum ada transaksi."
    )


# =========================================================
# ADD TRANSACTION
# =========================================================

st.markdown("---")

with st.expander("➕ Add Transaction"):

    with st.form("transaction_form"):

        col1, col2 = st.columns(2)

        with col1:

            transaction_date = st.date_input(
                "Date",
                value=date.today(),
            )

            transaction_type = st.selectbox(
                "Type",
                [
                    "Income",
                    "Expense",
                ],
            )

            category = st.text_input(
                "Category",
                placeholder=(
                    "Food, Salary, Gym, "
                    "Transport..."
                ),
            )

        with col2:

            description = st.text_input(
                "Description",
                placeholder="Optional",
            )

            amount = st.number_input(
                "Amount",
                min_value=0,
                step=1000,
            )

            account = st.text_input(
                "Account",
                placeholder=(
                    "BNI, SeaBank, Cash..."
                ),
            )

        submit = st.form_submit_button(
            "💾 Save Transaction"
        )

        if submit:

            if amount <= 0:

                st.error(
                    "Amount harus lebih dari 0."
                )

            elif not category:

                st.error(
                    "Category wajib diisi."
                )

            else:

                new_transaction = pd.DataFrame(
                    [
                        {
                            "date": (
                                transaction_date
                                .isoformat()
                            ),
                            "type": (
                                transaction_type
                            ),
                            "category": category,
                            "description": description,
                            "amount": amount,
                            "account": account,
                        }
                    ]
                )

                save_transaction(
                    new_transaction
                )

                st.success(
                    "Transaction berhasil disimpan!"
                )

                st.rerun()
