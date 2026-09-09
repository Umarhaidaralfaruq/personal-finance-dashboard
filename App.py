import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from datetime import date

# =========================================================
# CONFIG & SETUP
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

ACCOUNT_OPTIONS = {
    "BRI — Liquid Cash": "Liquid Cash",
    "BNI — Liquid Cash": "Liquid Cash",
    "SeaBank — Liquid Cash": "Liquid Cash",
    "SeaBank — Deposito": "Deposito",
    "Bibit — Investment": "Investment",
    "Emas Fisik (Antam)": "Commodity",
    "Piutang — Teman": "Receivable",
}

# =========================================================
# CREAM / PASTEL THEME CSS
# =========================================================
st.markdown(
    """
    <style>
        /* Global Background & Font (Creamy / Warm Tone) */
        .stApp { background-color: #FDFBF7; font-family: 'Inter', 'Helvetica Neue', sans-serif; color: #4A4238; }
        .main .block-container { max-width: 1250px; padding-top: 1.5rem; padding-bottom: 3rem; }
        
        /* Sidebar Styling (Soft Warm Sand) */
        section[data-testid="stSidebar"] { background-color: #F5EFE6; border-right: 1px solid #EAE3D2; }
        .stRadio p { font-weight: 600; color: #5C544E; }
        
        /* Custom Metric Cards */
        div[data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #EAE3D2;
            padding: 20px 15px !important;
            border-radius: 12px;
            box-shadow: 0 4px 10px rgba(186, 178, 165, 0.1);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        div[data-testid="stMetric"]:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 15px rgba(186, 178, 165, 0.2);
        }
        div[data-testid="stMetricLabel"] {
            color: #8C847A; font-size: 0.85rem !important; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; white-space: nowrap !important;
        }
        div[data-testid="stMetricValue"] {
            color: #4A4238; font-weight: 800; font-size: 1.6rem !important; margin-top: 5px; white-space: nowrap !important;
        }
        
        /* Form & Container Borders */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 12px; border: 1px solid #EAE3D2; background: #FFFFFF; box-shadow: 0 2px 5px rgba(186, 178, 165, 0.05);
        }
        
        /* Buttons (Soft Taupe) */
        .stButton > button { border-radius: 8px; font-weight: 600; border: 1px solid #D5CDBC; color: #5C544E; transition: all 0.2s; }
        .stButton > button[kind="primary"] { background-color: #A39B8E; color: white; border: none; }
        .stButton > button[kind="primary"]:hover { background-color: #8E8578; box-shadow: 0 4px 6px rgba(163, 155, 142, 0.3); }
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] { gap: 15px; }
        .stTabs [data-baseweb="tab"] {
            height: 50px; font-weight: 600; color: #8C847A; border-radius: 6px 6px 0 0; padding: 0 20px;
        }
        .stTabs [aria-selected="true"] { color: #4A4238 !important; border-bottom: 3px solid #A39B8E !important; background: rgba(163,155,142,0.08); }
        
        /* Headers & Texts */
        h1, h2, h3, h4, h5, h6 { color: #4A4238; letter-spacing: -0.01em; font-weight: 800; }
        .muted-text { color: #8C847A; font-size: 0.95rem; line-height: 1.5; margin-bottom: 20px; }
        
        /* Inputs & Selectbox */
        .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div, .stDateInput input {
            border-color: #EAE3D2 !important; background-color: #FFFFFF !important; color: #4A4238 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================
# HELPERS & DATA LOADERS
# =========================================================

def rupiah(value):
    if pd.isna(value) or value is None: return "Rp 0"
    return f"Rp {float(value):,.0f}".replace(",", ".")

def load_transactions():
    if not TRANSACTION_FILE.exists(): return pd.DataFrame(columns=["date", "type", "note", "amount", "account"])
    df = pd.read_csv(TRANSACTION_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df["type"] = df["type"].astype(str).str.title()
    return df.dropna(subset=["date"])

def load_assets():
    if not ASSET_FILE.exists(): return pd.DataFrame(columns=["date", "account", "balance"])
    df = pd.read_csv(ASSET_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["balance"] = pd.to_numeric(df["balance"], errors="coerce").fillna(0)
    return df.dropna(subset=["date"])

def load_goals():
    if not GOAL_FILE.exists(): return pd.DataFrame(columns=["goal", "target", "current", "unit"])
    try: df = pd.read_csv(GOAL_FILE)
    except pd.errors.ParserError:
        GOAL_FILE.unlink()
        return pd.DataFrame(columns=["goal", "target", "current", "unit"])
    
    df["target"] = pd.to_numeric(df["target"], errors="coerce").fillna(0)
    df["current"] = pd.to_numeric(df["current"], errors="coerce").fillna(0)
    if "unit" not in df.columns: df["unit"] = "Rp"
    return df

def append_csv(df, path):
    header = not path.exists()
    df.to_csv(path, mode="a", header=header, index=False)

def latest_asset_balances(assets):
    if assets.empty: return pd.DataFrame(columns=["account", "balance"])
    latest_dates = assets.groupby("account")["date"].max().reset_index()
    return latest_dates.merge(assets, on=["account", "date"], how="left")[["account", "balance"]]

def render_page_header(title, subtitle):
    st.markdown(f"""
        <div style="margin-bottom: 20px;">
            <h1 style="margin: 0; padding: 0; font-size: 2.2rem; color: #4A4238;">{title}</h1>
            <div class="muted-text">{subtitle}</div>
        </div>
    """, unsafe_allow_html=True)

# =========================================================
# LOAD DATA
# =========================================================

transactions = load_transactions()
assets = load_assets()
goals = load_goals()

# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:
    st.markdown("""
        <div style="padding: 10px 0 20px 0;">
            <h2 style="margin:0; font-size: 1.6rem; color:#4A4238;">Finance<span style="color:#A39B8E;">.Hub</span></h2>
            <div style="color:#8C847A; font-size:0.85rem; font-weight:500;">Wealth Management System</div>
        </div>
    """, unsafe_allow_html=True)

    page = st.radio("MENU UTAMA", ["📊 Overview", "💸 Cashflow", "🏦 Assets", "🎯 Goals"], label_visibility="collapsed")
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    with st.expander("⚙️ System Control"):
        st.caption("Data tersimpan lokal (CSV).")
        if st.button("Reset Database", type="primary", use_container_width=True):
            for file in [TRANSACTION_FILE, ASSET_FILE, GOAL_FILE]:
                if file.exists(): file.unlink()
            st.cache_data.clear() 
            st.rerun()

# =========================================================
# PAGE 1: OVERVIEW
# =========================================================

if page == "📊 Overview":
    render_page_header("Executive Summary", "Posisi kekayaan dan ringkasan arus kas Anda saat ini.")

    # Hitung Aset dengan deteksi kata cerdas (Anti-Gagal)
    latest_assets = latest_asset_balances(assets)
    total_assets = latest_assets["balance"].sum() if not latest_assets.empty else 0
    liquid_assets, investment_assets, commodity_assets, receivable_assets = 0, 0, 0, 0

    if not latest_assets.empty:
        for _, row in latest_assets.iterrows():
            acc = str(row["account"])
            bal = row["balance"]
            acc_lower = acc.lower()
            
            # Deteksi otomatis berdasarkan kata kunci di nama akun
            if "piutang" in acc_lower: 
                receivable_assets += bal
            elif "emas" in acc_lower or "commodity" in acc_lower: 
                commodity_assets += bal
            elif "invest" in acc_lower or "bibit" in acc_lower: 
                investment_assets += bal
            else: 
                liquid_assets += bal

    # Hitung Cashflow
    latest_month = pd.Period(date.today().strftime('%Y-%m'), freq='M')
    monthly_income, monthly_expense, monthly_saving = 0, 0, 0
    if not transactions.empty:
        latest_month = transactions["date"].dt.to_period("M").max()
        md = transactions[transactions["date"].dt.to_period("M") == latest_month]
        monthly_income = md.loc[md["type"] == "Income", "amount"].sum()
        monthly_expense = md.loc[md["type"] == "Expense", "amount"].sum()
        monthly_saving = monthly_income - monthly_expense

    # KPI Row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Net Worth", rupiah(total_assets))
    c2.metric("Liquid Cash", rupiah(liquid_assets))
    c3.metric("Invest & Commodity", rupiah(investment_assets + commodity_assets))
    c4.metric(f"Saving ({latest_month.strftime('%b %y')})", rupiah(monthly_saving))
    st.write("")

    # Chart Row
    col_chart1, col_chart2 = st.columns([1.8, 1])
    
    with col_chart1:
        st.markdown("**Trend Arus Kas Bulanan**")
        if not transactions.empty:
            monthly = transactions.assign(month=transactions["date"].dt.to_period("M").astype(str)).groupby(["month", "type"], as_index=False)["amount"].sum()
            pivot = monthly.pivot(index="month", columns="type", values="amount").fillna(0)
            for c in ["Income", "Expense"]:
                if c not in pivot.columns: pivot[c] = 0
            pivot["Saving"] = pivot["Income"] - pivot["Expense"]
            chart_data = pivot.reset_index().melt(id_vars="month", value_vars=["Income", "Expense", "Saving"], var_name="Type", value_name="Amount")
            
            # Warna Pastel Lembut
            pastel_colors = {"Income":"#A8D8B9", "Expense":"#F19C99", "Saving":"#A9CCE3"}
            
            fig = px.bar(chart_data, x="month", y="Amount", color="Type", barmode="group", color_discrete_map=pastel_colors)
            fig.update_layout(height=350, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", legend_title="")
            fig.update_yaxes(showgrid=True, gridcolor="#EAE3D2")
            
            # Matatkan Toolbar Plotly
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        else:
            st.info("Belum ada data historis.")

    with col_chart2:
        st.markdown("**Distribusi Aset**")
        allocation = pd.DataFrame({"Type": ["Liquid Cash", "Investment", "Commodity", "Receivable"], "Amount": [liquid_assets, investment_assets, commodity_assets, receivable_assets]})
        allocation = allocation[allocation["Amount"] > 0]
        
        if not allocation.empty:
            # Palet warna pastel/cream untuk pie chart
            pie_colors = ["#A9CCE3", "#A8D8B9", "#F9E79F", "#D7BDE2"]
            
            fig = px.pie(allocation, names="Type", values="Amount", hole=0.6, color_discrete_sequence=pie_colors)
            fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), showlegend=True, paper_bgcolor="rgba(0,0,0,0)")
            
            # Matatkan Toolbar Plotly
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        else:
            st.info("Aset kosong.")

    # Rekonsiliasi
    st.markdown("---")
    st.markdown("**Audit Rekonsiliasi Aset**")
    actual_growth = 0
    if not assets.empty and len(assets["date"].dt.to_period("M").unique()) > 1:
        asset_m = assets.sort_values("date").groupby([assets["date"].dt.to_period("M"), "account"]).last()["balance"].groupby(level=0).sum()
        if latest_month in asset_m.index and (latest_month - 1) in asset_m.index:
            actual_growth = asset_m[latest_month] - asset_m[latest_month - 1]
    
    untracked_leak = actual_growth - monthly_saving
    g1, g2, g3 = st.columns(3)
    g1.metric("Expected Saving (Dari Cashflow)", rupiah(monthly_saving))
    g2.metric("Actual Asset Growth (Dari Saldo)", rupiah(actual_growth))
    g3.metric("Unrecorded Difference", rupiah(untracked_leak), delta="Kebocoran Dana" if untracked_leak < 0 else "Extra Gain (Bunga/Emas)", delta_color="normal")


# =========================================================
# PAGE 2: CASHFLOW (Monthly Report)
# =========================================================

elif page == "💸 Cashflow":
    render_page_header("Cashflow Management", "Catat pemasukan dan pengeluaran harian Anda.")
    
    tab1, tab2 = st.tabs(["📝 Catat Transaksi", "📋 Laporan & Histori"])
    
    with tab1:
        with st.container(border=True):
            st.markdown("<h3 style='margin-bottom:15px; font-size:1.2rem;'>Input Mutasi Baru</h3>", unsafe_allow_html=True)
            with st.form("transaction_form"):
                col1, col2 = st.columns(2)
                with col1:
                    t_date = st.date_input("Tanggal", value=date.today())
                    t_type = st.selectbox("Jenis", ["Income", "Expense"])
                with col2:
                    acc = st.selectbox("Akun Sumber/Tujuan", list(ACCOUNT_OPTIONS.keys()))
                    amt = st.number_input("Nominal (Rp)", min_value=0, step=100000, format="%d")
                
                note = st.selectbox("Kategori / Catatan", ["Gaji", "Tunjangan", "Uang Makan", "Bulanan", "Biaya Admin Bank", "Lainnya"])
                
                if st.form_submit_button("Simpan Transaksi", type="primary", use_container_width=True):
                    if amt <= 0: st.error("Nominal tidak valid.")
                    else:
                        append_csv(pd.DataFrame([{"date": t_date, "type": t_type, "note": note, "amount": amt, "account": acc}]), TRANSACTION_FILE)
                        st.success("Tersimpan!")
                        st.rerun()
                        
    with tab2:
        if not transactions.empty:
            st.markdown("**Histori Transaksi**")
            hist = transactions.sort_values("date", ascending=False).copy()
            h_disp = hist.copy()
            h_disp["date"] = h_disp["date"].dt.strftime("%d %b %Y")
            h_disp["amount"] = h_disp["amount"].map(rupiah)
            st.dataframe(h_disp.rename(columns=lambda x: x.title()), use_container_width=True, hide_index=True)
            
            with st.expander("Hapus Transaksi"):
                hist["label"] = hist["date"].dt.strftime("%Y-%m-%d") + " | " + hist["type"] + " | " + hist["amount"].map(rupiah) + " | " + hist["note"]
                opts = hist["label"].to_dict()
                sel = st.selectbox("Pilih data:", options=list(opts.keys()), format_func=lambda x: opts[x])
                if st.button("Hapus", type="primary"):
                    raw = pd.read_csv(TRANSACTION_FILE).drop(sel)
                    raw.to_csv(TRANSACTION_FILE, index=False)
                    st.rerun()
        else:
            st.info("Belum ada transaksi.")

# =========================================================
# PAGE 3: ASSETS
# =========================================================

elif page == "🏦 Assets":
    render_page_header("Asset Snapshot", "Perbarui saldo akhir rekening, e-wallet, investasi, atau piutang.")
    
    tab1, tab2 = st.tabs(["💼 Posisi Terkini", "🔄 Update Saldo"])
    
    with tab1:
        latest = latest_asset_balances(assets)
        if not latest.empty:
            st.markdown("**Daftar Aset Aktif**")
            disp = []
            for _, r in latest.iterrows():
                acc = r["account"]
                # Cek kategori pintar agar konsisten
                if "piutang" in acc.lower(): cat = "Receivable"
                elif "emas" in acc.lower(): cat = "Commodity"
                elif "invest" in acc.lower() or "bibit" in acc.lower(): cat = "Investment"
                else: cat = ACCOUNT_OPTIONS.get(acc, "Liquid Cash")
                
                disp.append({"Akun": acc, "Kategori": cat, "Saldo": rupiah(r["balance"])})
                
            st.dataframe(pd.DataFrame(disp), use_container_width=True, hide_index=True)
            
            st.markdown("---")
            st.markdown("**Riwayat Update Saldo**")
            h_disp = assets.sort_values("date", ascending=False).copy()
            h_disp["date"] = h_disp["date"].dt.strftime("%d %b %Y")
            h_disp["balance"] = h_disp["balance"].map(rupiah)
            st.dataframe(h_disp.rename(columns=lambda x: x.title()), use_container_width=True, hide_index=True)
            
            with st.expander("Hapus Riwayat Aset"):
                assets["lbl"] = assets["date"].dt.strftime("%Y-%m-%d") + " | " + assets["account"] + " | " + assets["balance"].map(rupiah)
                opts = assets["lbl"].to_dict()
                sel = st.selectbox("Pilih data:", options=list(opts.keys()), format_func=lambda x: opts[x])
                if st.button("Hapus", type="primary"):
                    pd.read_csv(ASSET_FILE).drop(sel).to_csv(ASSET_FILE, index=False)
                    st.rerun()
        else:
            st.info("Belum ada data aset.")
            
    with tab2:
        with st.container(border=True):
            st.markdown("<h3 style='margin-bottom:15px; font-size:1.2rem;'>Form Opname Aset</h3>", unsafe_allow_html=True)
            with st.form("asset_form"):
                c1, c2, c3 = st.columns(3)
                with c1: a_date = st.date_input("Tanggal", value=date.today())
                
                # Biarkan user mengetik custom jika piutang baru/emas dll
                # Tapi berikan opsi dari yang udah ada
                akun_lama = assets["account"].unique().tolist() if not assets.empty else []
                gabungan_akun = list(set(list(ACCOUNT_OPTIONS.keys()) + akun_lama))
                
                with c2: a_acc = st.selectbox("Akun / Instrumen", gabungan_akun)
                with c3: a_bal = st.number_input("Saldo Akhir Terkini", min_value=0, step=100000)
                
                if st.form_submit_button("Simpan Snapshot", type="primary", use_container_width=True):
                    append_csv(pd.DataFrame([{"date": a_date, "account": a_acc, "balance": a_bal}]), ASSET_FILE)
                    st.success("Saldo diperbarui!")
                    st.rerun()

# =========================================================
# PAGE 4: GOALS
# =========================================================

elif page == "🎯 Goals":
    render_page_header("Financial Goals", "Alokasikan kekayaan Anda ke berbagai tujuan masa depan.")
    
    latest_a = latest_asset_balances(assets)
    tot_rp = latest_a["balance"].sum() if not latest_a.empty else 0
    latest_g = goals.drop_duplicates(subset=["goal"], keep="last") if not goals.empty else pd.DataFrame()
    tot_alloc = latest_g[latest_g["unit"] == "Rp"]["current"].sum() if not latest_g.empty else 0
    unalloc = tot_rp - tot_alloc

    st.markdown("**Status Alokasi Aset (Rupiah)**")
    c1, c2, c3 = st.columns(3)
    c1.metric("Kekayaan Tersedia", rupiah(tot_rp))
    c2.metric("Teralokasi ke Target", rupiah(tot_alloc))
    c3.metric("Belum Dialokasikan", rupiah(unalloc), delta="Over-allocated!" if unalloc < 0 else "Aman", delta_color="inverse" if unalloc < 0 else "normal")
    if unalloc < 0: st.error("⚠️ Alokasi melebihi uang fisik!")
    
    st.write("---")
    
    tab1, tab2 = st.tabs(["🚀 Progres Berjalan", "⚙️ Kelola Target"])
    
    with tab1:
        if not latest_g.empty:
            cols = st.columns(3)
            for i, (_, g) in enumerate(latest_g.iterrows()):
                tgt, cur, uni = g["target"], g["current"], g.get("unit", "Rp")
                prog = min(max((cur / tgt) if tgt > 0 else 0, 0), 1)
                ftgt = f"{tgt:,.2f} gr" if uni == "Gram" else rupiah(tgt)
                fcur = f"{cur:,.2f} gr" if uni == "Gram" else rupiah(cur)
                
                with cols[i % 3]:
                    with st.container(border=True):
                        st.markdown(f"<div style='font-size:1.1rem; font-weight:700; color:#4A4238;'>{g['goal']}</div>", unsafe_allow_html=True)
                        st.markdown(f"<div style='font-size:1.8rem; font-weight:800; margin:10px 0; color:#A39B8E;'>{prog*100:.1f}%</div>", unsafe_allow_html=True)
                        st.progress(prog)
                        st.markdown(f"<div style='font-size:0.85rem; color:#8C847A; margin-top:5px;'>{fcur} / {ftgt}</div>", unsafe_allow_html=True)
        else:
            st.info("Belum ada target.")
            
    with tab2:
        if not latest_g.empty:
            t_upd, t_new = st.tabs(["Update Saldo Target", "Buat Target Baru"])
            with t_upd:
                with st.form("upd_g"):
                    c1, c2 = st.columns(2)
                    with c1: sel_g = st.selectbox("Pilih Target", latest_g["goal"].tolist())
                    with c2: add_a = st.number_input("Nominal (Minus utk tarik)", step=1.0)
                    if st.form_submit_button("Update", type="primary", use_container_width=True):
                        if add_a == 0: st.error("Isi nominal!")
                        else:
                            old = latest_g[latest_g["goal"] == sel_g].iloc[0]
                            append_csv(pd.DataFrame([{"goal": sel_g, "target": old["target"], "current": old["current"]+add_a, "unit": old["unit"]}]), GOAL_FILE)
                            st.rerun()
            with t_new:
                with st.form("new_g"):
                    c1, c2, c3, c4 = st.columns([3,1,2,2])
                    with c1: g_nm = st.text_input("Nama Target")
                    with c2: g_un = st.selectbox("Satuan", ["Rp", "Gram"])
                    with c3: g_tg = st.number_input("Target Angka", min_value=0.0, step=1.0)
                    with c4: g_cr = st.number_input("Terkumpul", min_value=0.0, step=1.0)
                    if st.form_submit_button("Simpan", type="primary", use_container_width=True):
                        if not g_nm or g_tg <= 0: st.error("Data tidak valid.")
                        else:
                            append_csv(pd.DataFrame([{"goal": g_nm, "target": g_tg, "current": g_cr, "unit": g_un}]), GOAL_FILE)
                            st.rerun()
        else:
            with st.form("init_g"):
                c1, c2, c3, c4 = st.columns([3,1,2,2])
                with c1: g_nm = st.text_input("Nama Target")
                with c2: g_un = st.selectbox("Satuan", ["Rp", "Gram"])
                with c3: g_tg = st.number_input("Target Angka", min_value=0.0, step=1.0)
                with c4: g_cr = st.number_input("Terkumpul", min_value=0.0, step=1.0)
                if st.form_submit_button("Buat Target Pertama", type="primary", use_container_width=True):
                    if not g_nm or g_tg <= 0: st.error("Data tidak valid.")
                    else:
                        append_csv(pd.DataFrame([{"goal": g_nm, "target": g_tg, "current": g_cr, "unit": g_un}]), GOAL_FILE)
                        st.rerun()
