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
    initial_sidebar_state="expanded",
)

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

TRANSACTION_FILE = DATA_DIR / "transactions.csv"
ASSET_FILE = DATA_DIR / "assets.csv"
GOAL_FILE = DATA_DIR / "goals.csv"


# =========================================================
# CONSTANTS
# =========================================================

ACCOUNT_OPTIONS = {
    "BRI — Liquid Cash": "Liquid Cash",
    "BNI — Liquid Cash": "Liquid Cash",
    "SeaBank — Liquid Cash": "Liquid Cash",
    "Bibit — Investment": "Investment",
    "Piutang — Keluarga": "Receivable",
    "Emas Fisik (Antam)": "Commodity",
}


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown(
    """
    <style>
        /* Global */
        .stApp { background: #f7f8fa; }
        .main .block-container { max-width: 1400px; padding-top: 2rem; padding-bottom: 3rem; }
        /* Sidebar */
        section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e8eaed; }
        section[data-testid="stSidebar"] .block-container { padding-top: 2rem; }
        /* Typography */
        h1, h2, h3 { letter-spacing: -0.02em; }
        /* Metric cards */
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #e8eaed;
            padding: 15px 12px !important; /* Kurangi padding bawaan agar ruang lebih lega */
            border-radius: 16px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.025);
        }

        div[data-testid="stMetricLabel"] {
            color: #6b7280;
            font-size: 0.85rem !important;
            white-space: nowrap !important; /* Mencegah judul turun ke baris baru */
        }

        div[data-testid="stMetricValue"] {
            color: #111827;
            font-weight: 700;
            font-size: 1.3rem !important; /* Perkecil font angka dari default Streamlit */
            white-space: nowrap !important; 
        }
        /* Containers */
        div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; }
        /* Buttons */
        .stButton > button { border-radius: 10px; border: 1px solid #d9dde3; font-weight: 600; }
        /* Inputs */
        .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div, .stDateInput input { border-radius: 10px; }
        /* Tabs */
        button[data-baseweb="tab"] { font-weight: 600; }
        /* Hide unnecessary Streamlit spacing */
        .element-container { margin-bottom: 0.25rem; }
        /* Small label */
        .muted { color: #6b7280; font-size: 0.9rem; }
        .section-title { font-size: 1.15rem; font-weight: 700; margin-bottom: 0.8rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# HELPERS
# =========================================================

def rupiah(value):
    if pd.isna(value) or value is None:
        return "Rp 0"
    return f"Rp {float(value):,.0f}".replace(",", ".")

def load_transactions():
    if not TRANSACTION_FILE.exists():
        return pd.DataFrame(columns=["date", "type", "note", "amount", "account"])
    df = pd.read_csv(TRANSACTION_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df["type"] = df["type"].astype(str).str.title()
    return df.dropna(subset=["date"])

def load_assets():
    if not ASSET_FILE.exists():
        return pd.DataFrame(columns=["date", "account", "balance"])
    df = pd.read_csv(ASSET_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["balance"] = pd.to_numeric(df["balance"], errors="coerce").fillna(0)
    return df.dropna(subset=["date"])

def load_goals():
    if not GOAL_FILE.exists():
        return pd.DataFrame(columns=["goal", "target", "current", "unit"])
    
    try:
        # Mencoba membaca file CSV
        df = pd.read_csv(GOAL_FILE)
    except pd.errors.ParserError:
        # Jika file korup/kolom berantakan, hapus file rusak tersebut
        GOAL_FILE.unlink()
        st.warning("Data goals.csv sebelumnya korup dan telah di-reset otomatis.")
        return pd.DataFrame(columns=["goal", "target", "current", "unit"])

    df["target"] = pd.to_numeric(df["target"], errors="coerce").fillna(0)
    df["current"] = pd.to_numeric(df["current"], errors="coerce").fillna(0)
    
    # Fitur kompatibilitas untuk CSV lama
    if "unit" not in df.columns:
        df["unit"] = "Rp"
        
    return df

def append_csv(df, path):
    header = not path.exists()
    df.to_csv(path, mode="a", header=header, index=False)

def latest_asset_balances(assets):
    if assets.empty:
        return pd.DataFrame(columns=["account", "balance"])
    latest_dates = assets.groupby("account")["date"].max().reset_index()
    latest = latest_dates.merge(assets, on=["account", "date"], how="left")
    return latest[["account", "balance"]]


# =========================================================
# LOAD DATA
# =========================================================

transactions = load_transactions()
assets = load_assets()
goals = load_goals()


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    st.markdown(
        """
        <div style="font-size: 1.45rem; font-weight: 800; margin-bottom: 0.2rem;">
            Personal Finance
        </div>
        <div style="color:#6b7280; font-size:0.88rem; margin-bottom:1.5rem;">
            Your financial overview
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Navigation",
        ["Overview", "Monthly Report", "Assets", "Goals"],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.caption("Data is stored locally in CSV files.")
    st.write("")
    st.write("")
    with st.expander("⚠️ Danger Zone"):
        if st.button("Reset All Data", type="primary", use_container_width=True):
            for file in [TRANSACTION_FILE, ASSET_FILE, GOAL_FILE]:
                if file.exists():
                    file.unlink()
            st.cache_data.clear() 
            st.rerun()

# =========================================================
# OVERVIEW
# =========================================================

if page == "Overview":
    st.title("Overview")
    st.markdown('<div class="muted">Your financial position at a glance.</div>', unsafe_allow_html=True)
    st.write("")

    # -----------------------------------------------------
    # Current asset value
    # -----------------------------------------------------
    latest_assets = latest_asset_balances(assets)
    total_assets = latest_assets["balance"].sum() if not latest_assets.empty else 0

    liquid_assets = 0
    investment_assets = 0
    commodity_assets = 0
    receivable_assets = 0

    if not latest_assets.empty:
        for _, row in latest_assets.iterrows():
            account = row["account"]
            balance = row["balance"]
            asset_type = ACCOUNT_OPTIONS.get(account, "Liquid Cash") # Default ke Liquid Cash

            if asset_type == "Investment":
                investment_assets += balance
            elif asset_type == "Commodity":
                commodity_assets += balance
            elif asset_type == "Receivable":
                receivable_assets += balance
            else:
                liquid_assets += balance

    # -----------------------------------------------------
    # Current / latest month
    # (Biarkan bagian transaksi bulanan ini tetap sama seperti kode lo yang ada)
    # -----------------------------------------------------
    # Current / latest month
    # -----------------------------------------------------
    if not transactions.empty:
        latest_month = transactions["date"].dt.to_period("M").max()
        month_data = transactions[transactions["date"].dt.to_period("M") == latest_month]

        monthly_income = month_data.loc[month_data["type"] == "Income", "amount"].sum()
        monthly_expense = month_data.loc[month_data["type"] == "Expense", "amount"].sum()
        monthly_saving = monthly_income - monthly_expense
        month_label = latest_month.strftime("%B %Y")
    else:
        latest_month = pd.Period(date.today().strftime('%Y-%m'), freq='M')
        monthly_income = 0
        monthly_expense = 0
        monthly_saving = 0
        month_label = "-"

    # -----------------------------------------------------
    # KPI
    # -----------------------------------------------------
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Assets", rupiah(total_assets))
    c2.metric("Liquid Cash", rupiah(liquid_assets))
    c3.metric("Investment", rupiah(investment_assets))
    c4.metric(f"Saving — {month_label}", rupiah(monthly_saving))

    st.write("")

    # -----------------------------------------------------
    # Monthly performance
    # -----------------------------------------------------
    left, right = st.columns([1.6, 1], gap="large")

    with left:
        st.subheader("Monthly Cashflow")
        if not transactions.empty:
            monthly = (
                transactions.assign(month=transactions["date"].dt.to_period("M").astype(str))
                .groupby(["month", "type"], as_index=False)["amount"]
                .sum()
            )

            pivot = monthly.pivot(index="month", columns="type", values="amount").fillna(0)
            
            for col in ["Income", "Expense"]:
                if col not in pivot.columns:
                    pivot[col] = 0

            pivot["Saving"] = pivot["Income"] - pivot["Expense"]

            chart_data = pivot.reset_index().melt(
                id_vars="month",
                value_vars=["Income", "Expense", "Saving"],
                var_name="Type",
                value_name="Amount"
            )

            fig = px.bar(chart_data, x="month", y="Amount", color="Type", barmode="group")

            fig.update_layout(
                height=390,
                margin=dict(l=0, r=0, t=20, b=0),
                legend_title="",
                xaxis_title="",
                yaxis_title="",
                plot_bgcolor="white",
                paper_bgcolor="white",
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Belum ada laporan bulanan.")

    # -----------------------------------------------------
    # Savings rate
    # -----------------------------------------------------
    with right:
        st.subheader("Savings Rate")
        if monthly_income > 0:
            rate = (monthly_saving / monthly_income * 100)
        else:
            rate = 0

        st.metric("Current Month", f"{rate:.1f}%")
        st.progress(min(max(rate / 100, 0), 1))
        st.caption(f"{rupiah(monthly_saving)} saved from {rupiah(monthly_income)} income.")
        st.write("")
        st.subheader("Asset Allocation")

        # Masukkan semua kategori aset ke dalam Pie Chart
        allocation_data = {
            "Type": ["Liquid Cash", "Investment", "Commodity", "Receivable (Piutang)"],
            "Amount": [liquid_assets, investment_assets, commodity_assets, receivable_assets]
        }
        
        allocation = pd.DataFrame(allocation_data)
        # Filter hanya aset yang nilainya lebih dari 0 agar chartnya bersih
        allocation = allocation[allocation["Amount"] > 0]

        if not allocation.empty:
            fig = px.pie(allocation, names="Type", values="Amount", hole=0.55)
            fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), showlegend=True)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Belum ada asset snapshot.")
    # -----------------------------------------------------
    # RECONCILIATION: ASSET GROWTH VS SAVING 
    # -----------------------------------------------------
    st.write("---")
    st.subheader("Asset Growth vs Saving")
    
    if not assets.empty and len(assets["date"].dt.to_period("M").unique()) > 1:
        asset_monthly = (
            assets.sort_values("date")
            .groupby([assets["date"].dt.to_period("M"), "account"])
            .last()["balance"]
            .groupby(level=0).sum()
        )
        
        if latest_month in asset_monthly.index and (latest_month - 1) in asset_monthly.index:
            actual_growth = asset_monthly[latest_month] - asset_monthly[latest_month - 1]
        else:
            actual_growth = 0
    else:
        actual_growth = 0

    untracked_leak = actual_growth - monthly_saving

    g1, g2, g3 = st.columns(3)
    g1.metric("Expected Saving (Transactions)", rupiah(monthly_saving))
    g2.metric("Actual Asset Growth (Snapshots)", rupiah(actual_growth))
    g3.metric(
        "Unrecorded Difference", 
        rupiah(untracked_leak),
        delta="Leak/Loss" if untracked_leak < 0 else "Extra Gain",
        delta_color="normal"
    )


# =========================================================
# MONTHLY REPORT
# =========================================================

elif page == "Monthly Report":
    st.title("Monthly Report")
    st.markdown('<div class="muted">Catat pemasukan dan pengeluaran. Tabungan dihitung otomatis.</div>', unsafe_allow_html=True)
    st.write("")

    with st.container(border=True):
        st.subheader("Add Record")

        with st.form("transaction_form"):
            col1, col2 = st.columns(2)

            with col1:
                transaction_date = st.date_input("Date", value=date.today())
                transaction_type = st.selectbox("Type", ["Income", "Expense"])

            with col2:
                account = st.selectbox("Account", list(ACCOUNT_OPTIONS.keys()))
                amount = st.number_input("Amount", min_value=0, step=100000, format="%d")

            note = st.selectbox(
                "Note / Kategori",
                ["Gaji", "Tunjangan", "Uang Makan", "Bulanan", "Lainnya"]
            )

            submit = st.form_submit_button("Save Record", use_container_width=True)

            if submit:
                if amount <= 0:
                    st.error("Amount harus lebih dari 0.")
                else:
                    new_record = pd.DataFrame([{
                        "date": transaction_date, 
                        "type": transaction_type, 
                        "note": note, 
                        "amount": amount, 
                        "account": account
                    }])
                    append_csv(new_record, TRANSACTION_FILE)
                    st.success("Record berhasil disimpan.")
                    st.rerun()

    st.write("")
    st.subheader("Monthly Summary")

    if not transactions.empty:
        monthly = (
            transactions.assign(month=transactions["date"].dt.to_period("M").astype(str))
            .groupby(["month", "type"], as_index=False)["amount"].sum()
        )
        pivot = monthly.pivot(index="month", columns="type", values="amount").fillna(0)
        
        for col in ["Income", "Expense"]:
            if col not in pivot.columns: pivot[col] = 0
            
        pivot["Saving"] = pivot["Income"] - pivot["Expense"]
        pivot["Saving Rate"] = 0.0
        
        mask = pivot["Income"] > 0
        pivot.loc[mask, "Saving Rate"] = (pivot.loc[mask, "Saving"] / pivot.loc[mask, "Income"] * 100)

        summary = pivot.reset_index()[["month", "Income", "Expense", "Saving", "Saving Rate"]]
        summary["Income"] = summary["Income"].map(rupiah)
        summary["Expense"] = summary["Expense"].map(rupiah)
        summary["Saving"] = summary["Saving"].map(rupiah)
        summary["Saving Rate"] = summary["Saving Rate"].map(lambda x: f"{x:.1f}%")
        
        st.dataframe(
            summary.rename(columns={"month": "Month"}).sort_values("Month", ascending=False),
            use_container_width=True, hide_index=True
        )

        st.write("")
        st.subheader("Record History")

        history = transactions.sort_values("date", ascending=False).copy()
        history_display = history.copy()
        history_display["date"] = history_display["date"].dt.strftime("%d %b %Y")
        history_display["amount"] = history_display["amount"].map(rupiah)
        
        st.dataframe(
            history_display[["date", "type", "note", "amount", "account"]].rename(columns=lambda x: x.title()),
            use_container_width=True, hide_index=True,
        )

        st.write("")
        with st.expander("🗑️ Delete a Record"):
            history["delete_label"] = (
                history["date"].dt.strftime("%Y-%m-%d") + " | " + 
                history["type"] + " | " + 
                history["amount"].map(rupiah) + " | " + 
                history["note"].astype(str)
            )
            
            options = history["delete_label"].to_dict()
            selected_idx = st.selectbox(
                "Select transaction to delete", 
                options=list(options.keys()), 
                format_func=lambda x: options[x]
            )
            
            if st.button("Delete Selected Record", type="primary"):
                raw_df = pd.read_csv(TRANSACTION_FILE)
                raw_df = raw_df.drop(selected_idx)
                raw_df.to_csv(TRANSACTION_FILE, index=False)
                st.success("Record deleted successfully.")
                st.rerun()
    else:
        st.info("Belum ada data.")


# =========================================================
# ASSETS
# =========================================================

elif page == "Assets":
    st.title("Assets")
    st.markdown('<div class="muted">Pendataan posisi aset aktual per akun.</div>', unsafe_allow_html=True)
    st.write("")

    with st.container(border=True):
        st.subheader("Update Asset Balance")

        with st.form("asset_form"):
            col1, col2, col3 = st.columns(3)

            with col1:
                asset_date = st.date_input("Snapshot Date", value=date.today(), key="asset_date")
            with col2:
                asset_account = st.selectbox("Account", list(ACCOUNT_OPTIONS.keys()), key="asset_account")
            with col3:
                asset_balance = st.number_input("Current Balance", min_value=0, step=100000, format="%d", key="asset_balance")

            save_asset = st.form_submit_button("Save Asset Snapshot", use_container_width=True)

            if save_asset:
                asset_record = pd.DataFrame([{
                    "date": asset_date,
                    "account": asset_account,
                    "balance": asset_balance,
                }])

                append_csv(asset_record, ASSET_FILE)
                st.success("Asset berhasil diperbarui.")
                st.rerun()

    st.write("")
    st.subheader("Current Position")

    latest = latest_asset_balances(assets)

    if not latest.empty:
        display = []
        for _, row in latest.iterrows():
            account = row["account"]
            display.append({
                "Account": account,
                "Type": ACCOUNT_OPTIONS.get(account, "-"),
                "Balance": rupiah(row["balance"])
            })

        st.dataframe(pd.DataFrame(display), use_container_width=True, hide_index=True)
        total = latest["balance"].sum()
        st.metric("Total Assets", rupiah(total))

        st.write("---")
        st.subheader("Asset History")
        
        history = assets.sort_values("date", ascending=False).copy()
        history_display = history.copy()
        history_display["date"] = history_display["date"].dt.strftime("%d %b %Y")
        history_display["balance"] = history_display["balance"].map(rupiah)
        
        st.dataframe(history_display, use_container_width=True, hide_index=True)

        with st.expander("🗑️ Delete Asset Record"):
            history["delete_label"] = (
                history["date"].dt.strftime("%Y-%m-%d") + " | " + 
                history["account"] + " | " + 
                history["balance"].map(rupiah)
            )
            
            options = history["delete_label"].to_dict()
            selected_idx = st.selectbox(
                "Pilih data aset yang ingin dihapus", 
                options=list(options.keys()), 
                format_func=lambda x: options[x]
            )
            
            if st.button("Delete Selected Asset", type="primary"):
                raw_df = pd.read_csv(ASSET_FILE)
                raw_df = raw_df.drop(selected_idx)
                raw_df.to_csv(ASSET_FILE, index=False)
                st.success("Asset record berhasil dihapus.")
                st.rerun()
    else:
        st.info("Belum ada asset snapshot.")


# =========================================================
# GOALS
# =========================================================

elif page == "Goals":
    st.title("Financial Goals")
    st.markdown('<div class="muted">Track the things you are saving for.</div>', unsafe_allow_html=True)
    st.write("")

    # -----------------------------------------------------
    # Allocation Check (Hanya Hitung Rupiah)
    # -----------------------------------------------------
    latest_assets = latest_asset_balances(assets)
    total_assets = latest_assets["balance"].sum() if not latest_assets.empty else 0
    
    if not goals.empty:
        latest_goals = goals.drop_duplicates(subset=["goal"], keep="last")
        # PENTING: Hanya Rupiah yang dihitung agar Gram emas tidak ikut tercampur
        total_allocated = latest_goals[latest_goals["unit"] == "Rp"]["current"].sum()
    else:
        latest_goals = pd.DataFrame()
        total_allocated = 0
        
    unallocated = total_assets - total_allocated

    st.subheader("Asset Allocation Check (Tunai)")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Real Assets", rupiah(total_assets))
    c2.metric("Total Tagged to Goals", rupiah(total_allocated))
    c3.metric(
        "Unallocated Balance", 
        rupiah(unallocated),
        delta="Over-allocated!" if unallocated < 0 else "Safe to allocate",
        delta_color="inverse" if unallocated < 0 else "normal"
    )

    if unallocated < 0:
        st.error("⚠️ Peringatan: Total alokasi target tunai lo melebihi uang fisik yang ada di rekening!")
        
    st.write("---")

    # -----------------------------------------------------
    # Form: Tabs untuk Update vs Buat Baru
    # -----------------------------------------------------
    st.subheader("Kelola Target Finansial")

    if not latest_goals.empty:
        tab1, tab2 = st.tabs(["📈 Update Progress", "➕ Buat Target Baru"])
        
        with tab1:
            with st.form("update_goal_form"):
                col1, col2 = st.columns(2)
                with col1:
                    selected_goal = st.selectbox("Pilih Target", latest_goals["goal"].tolist())
                with col2:
                    add_amount = st.number_input("Nominal Tambahan (Gunakan minus untuk tarik)", step=1.0)
                
                submit_update = st.form_submit_button("Update Progress", use_container_width=True)
                
                if submit_update:
                    if add_amount == 0:
                        st.error("Nominal tidak boleh 0.")
                    else:
                        old_record = latest_goals[latest_goals["goal"] == selected_goal].iloc[0]
                        new_current = old_record["current"] + add_amount
                        
                        update_record = pd.DataFrame([{
                            "goal": selected_goal,
                            "target": old_record["target"],
                            "current": new_current,
                            "unit": old_record["unit"]
                        }])
                        append_csv(update_record, GOAL_FILE)
                        
                        unit_label = "Gram" if old_record["unit"] == "Gram" else "Rp"
                        st.success(f"Progress {selected_goal} berhasil diupdate sebesar {add_amount:,.2f} {unit_label}.")
                        st.rerun()
                        
        with tab2:
            with st.form("new_goal_form"):
                col1, col2, col3, col4 = st.columns([3, 1, 2, 2])
                with col1:
                    goal_name = st.text_input("Goal Name", placeholder="Nikah (Emas)")
                with col2:
                    goal_unit = st.selectbox("Satuan", ["Rp", "Gram"])
                with col3:
                    target_amount = st.number_input("Target", min_value=0.0, step=1.0)
                with col4:
                    current_amount = st.number_input("Terkumpul", min_value=0.0, step=1.0)

                submit_new = st.form_submit_button("Save New Goal", use_container_width=True)

                if submit_new:
                    if not goal_name:
                        st.error("Nama target tidak boleh kosong.")
                    elif goal_name in latest_goals["goal"].values:
                        st.error("Nama target sudah ada! Gunakan tab 'Update Progress'.")
                    elif target_amount <= 0:
                        st.error("Target harus lebih dari 0.")
                    else:
                        new_goal = pd.DataFrame([{
                            "goal": goal_name,
                            "target": target_amount,
                            "current": current_amount,
                            "unit": goal_unit
                        }])
                        append_csv(new_goal, GOAL_FILE)
                        st.success("Target finansial baru berhasil dibuat.")
                        st.rerun()

    else:
        with st.container(border=True):
            with st.form("new_goal_form_initial"):
                col1, col2, col3, col4 = st.columns([3, 1, 2, 2])
                with col1:
                    goal_name = st.text_input("Goal Name", placeholder="Nikah (Emas)")
                with col2:
                    goal_unit = st.selectbox("Satuan", ["Rp", "Gram"])
                with col3:
                    target_amount = st.number_input("Target Amount", min_value=0.0, step=1.0)
                with col4:
                    current_amount = st.number_input("Initial Amount", min_value=0.0, step=1.0)

                submit_initial = st.form_submit_button("Save Goal", use_container_width=True)

                if submit_initial:
                    if not goal_name:
                        st.error("Nama target tidak boleh kosong.")
                    elif target_amount <= 0:
                        st.error("Target harus lebih dari 0.")
                    else:
                        new_goal = pd.DataFrame([{
                            "goal": goal_name,
                            "target": target_amount,
                            "current": current_amount,
                            "unit": goal_unit
                        }])
                        append_csv(new_goal, GOAL_FILE)
                        st.success("Target finansial berhasil dibuat.")
                        st.rerun()

    st.write("")
    st.subheader("Current Progress")

    if not latest_goals.empty:
        cols = st.columns(min(len(latest_goals), 3) if len(latest_goals) > 0 else 1)

        for i, (_, goal) in enumerate(latest_goals.iterrows()):
            target = goal["target"]
            current = goal["current"]
            unit = goal.get("unit", "Rp")
            
            progress = (current / target) if target > 0 else 0
            progress = min(max(progress, 0), 1)
            
            # Formatting pintar berdasarkan satuan
            if unit == "Gram":
                fmt_curr = f"{current:,.2f} gr"
                fmt_tgt = f"{target:,.2f} gr"
            else:
                fmt_curr = rupiah(current)
                fmt_tgt = rupiah(target)

            with cols[i % len(cols)]:
                with st.container(border=True):
                    st.subheader(goal["goal"])
                    st.metric("Progress", f"{progress * 100:.1f}%")
                    st.progress(progress)
                    st.caption(f"{fmt_curr} of {fmt_tgt}")

        st.write("---")
        with st.expander("🗑️ Delete a Goal Record"):
            
            def format_delete_label(row):
                u = row.get("unit", "Rp")
                if u == "Gram":
                    return f'{row["goal"]} | Target: {row["target"]:.2f} gr | Terkumpul: {row["current"]:.2f} gr'
                return f'{row["goal"]} | Target: {rupiah(row["target"])} | Terkumpul: {rupiah(row["current"])}'

            goals["delete_label"] = goals.apply(format_delete_label, axis=1)
            
            options = goals["delete_label"].to_dict()
            selected_idx = st.selectbox(
                "Pilih riwayat target yang ingin dihapus", 
                options=list(options.keys()), 
                format_func=lambda x: options[x]
            )
            
            if st.button("Delete Selected Goal", type="primary"):
                raw_df = pd.read_csv(GOAL_FILE)
                raw_df = raw_df.drop(selected_idx)
                raw_df.to_csv(GOAL_FILE, index=False)
                st.success("Goal record berhasil dihapus.")
                st.rerun()
    else:
        st.info("Belum ada financial goal.")
