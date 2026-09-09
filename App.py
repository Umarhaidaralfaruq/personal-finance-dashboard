import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date
from supabase import create_client, Client

# =========================================================
# CONFIG & SETUP
# =========================================================

st.set_page_config(page_title="Finance.Hub", page_icon="💰", layout="wide", initial_sidebar_state="expanded")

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
# CSS (CLEAN WHITE PASTEL)
# =========================================================
st.markdown(
    """
    <style>
        .stApp { background-color: #f8fafc; font-family: 'Inter', sans-serif; }
        .main .block-container { max-width: 1250px; padding-top: 1.5rem; padding-bottom: 3rem; }
        section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #e2e8f0; }
        div[data-testid="stMetric"] { background: linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%); border: 1px solid #e2e8f0; padding: 20px 15px !important; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); }
        div[data-testid="stMetricLabel"] { color: #64748b; font-size: 0.85rem !important; font-weight: 700; text-transform: uppercase; white-space: nowrap !important; }
        div[data-testid="stMetricValue"] { color: #0f172a; font-weight: 800; font-size: 1.6rem !important; margin-top: 5px; white-space: nowrap !important; }
        div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 12px; border: 1px solid #e2e8f0; background: #ffffff; }
        .stButton > button { border-radius: 8px; font-weight: 600; border: 1px solid #cbd5e1; }
        .stButton > button[kind="primary"] { background-color: #0f172a; color: white; border: none; }
        h1, h2, h3 { color: #0f172a; font-weight: 800; }
        .muted-text { color: #64748b; font-size: 0.95rem; margin-bottom: 20px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================
# SUPABASE CONNECTION & LOGIN
# =========================================================

@st.cache_resource
def init_connection() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

supabase = init_connection()

if "username" not in st.session_state:
    st.session_state.username = None

if not st.session_state.username:
    st.markdown("""<div style="text-align:center; margin-top:10vh;">
        <h1 style="font-size:3rem; color:#0f172a;">Finance<span style="color:#3b82f6;">.Hub</span></h1>
        <p class="muted-text">Wealth Management System</p>
    </div>""", unsafe_allow_html=True)
    
    with st.container(border=True):
        col1, col2, col3 = st.columns([1,2,1])
        with col2:
            st.markdown("### 👋 Selamat Datang")
            user_input = st.text_input("Username (Buat nama unik jika belum punya akun)", placeholder="contoh: budi123")
            if st.button("Masuk / Daftar", type="primary", use_container_width=True):
                if user_input.strip():
                    st.session_state.username = user_input.strip().lower()
                    st.rerun()
                else:
                    st.error("Username tidak boleh kosong.")
    st.stop()

USERNAME = st.session_state.username

# =========================================================
# HELPERS & DATA LOADERS
# =========================================================

def rupiah(value):
    if pd.isna(value) or value is None: return "Rp 0"
    return f"Rp {float(value):,.0f}".replace(",", ".")

def load_transactions():
    try:
        res = supabase.table("transactions").select("*").eq("username", USERNAME).execute()
        df = pd.DataFrame(res.data)
        if df.empty: return pd.DataFrame(columns=["id", "date", "type", "note", "amount", "account"])
        df["date"] = pd.to_datetime(df["date"])
        return df
    except Exception as e:
        # Ini akan memaksa error aslinya tampil di layar aplikasi!
        st.error(f"Pesan Error Asli dari Supabase: {str(e)}")
        st.stop()

def load_assets():
    res = supabase.table("assets").select("*").eq("username", USERNAME).execute()
    df = pd.DataFrame(res.data)
    if df.empty: return pd.DataFrame(columns=["id", "date", "account", "balance"])
    df["date"] = pd.to_datetime(df["date"])
    return df

def load_goals():
    res = supabase.table("goals").select("*").eq("username", USERNAME).execute()
    df = pd.DataFrame(res.data)
    if df.empty: return pd.DataFrame(columns=["id", "goal", "target", "current", "unit"])
    return df

def latest_asset_balances(assets_df):
    if assets_df.empty: return pd.DataFrame(columns=["account", "balance"])
    latest_dates = assets_df.groupby("account")["date"].max().reset_index()
    return latest_dates.merge(assets_df, on=["account", "date"], how="left")[["account", "balance"]]

def render_page_header(title, subtitle):
    st.markdown(f"<div><h1 style='margin:0; padding:0; font-size:2.2rem;'>{title}</h1><div class='muted-text'>{subtitle}</div></div>", unsafe_allow_html=True)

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
    st.markdown(f"""
        <div style="padding: 10px 0 20px 0;">
            <h2 style="margin:0; font-size: 1.6rem;">Finance<span style="color:#3b82f6;">.Hub</span></h2>
            <div style="color:#64748b; font-size:0.85rem;">User: <b>{USERNAME}</b></div>
        </div>
    """, unsafe_allow_html=True)
    page = st.radio("MENU", ["📊 Overview", "💸 Cashflow", "🏦 Assets", "🎯 Goals"], label_visibility="collapsed")
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.username = None
        st.rerun()

# =========================================================
# PAGE 1: OVERVIEW
# =========================================================
if page == "📊 Overview":
    render_page_header("Executive Summary", "Posisi kekayaan dan ringkasan arus kas Anda saat ini.")

    latest_assets = latest_asset_balances(assets)
    total_assets = latest_assets["balance"].sum() if not latest_assets.empty else 0
    liquid_assets, investment_assets, commodity_assets, receivable_assets = 0, 0, 0, 0

    if not latest_assets.empty:
        for _, row in latest_assets.iterrows():
            acc = str(row["account"]).lower()
            bal = float(row["balance"])
            if "piutang" in acc: receivable_assets += bal
            elif "emas" in acc or "commodity" in acc: commodity_assets += bal
            elif "invest" in acc or "bibit" in acc: investment_assets += bal
            else: liquid_assets += bal

    latest_month = pd.Period(date.today().strftime('%Y-%m'), freq='M')
    monthly_income, monthly_expense, monthly_saving = 0, 0, 0
    if not transactions.empty:
        latest_month = transactions["date"].dt.to_period("M").max()
        md = transactions[transactions["date"].dt.to_period("M") == latest_month]
        monthly_income = md.loc[md["type"] == "Income", "amount"].sum()
        monthly_expense = md.loc[md["type"] == "Expense", "amount"].sum()
        monthly_saving = monthly_income - monthly_expense

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Net Worth", rupiah(total_assets))
    c2.metric("Liquid Cash", rupiah(liquid_assets))
    c3.metric("Invest & Commodity", rupiah(investment_assets + commodity_assets))
    c4.metric(f"Saving ({latest_month.strftime('%b %y')})", rupiah(monthly_saving))
    st.write("")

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
            
            fig = px.bar(chart_data, x="month", y="Amount", color="Type", barmode="group", color_discrete_map={"Income":"#88d8b0", "Expense":"#ffb6b9", "Saving":"#8ecae6"})
            fig.update_layout(height=350, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", legend_title="")
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        else:
            st.info("Belum ada data historis.")

    with col_chart2:
        st.markdown("**Distribusi Aset**")
        allocation = pd.DataFrame({"Type": ["Liquid Cash", "Investment", "Commodity", "Receivable"], "Amount": [liquid_assets, investment_assets, commodity_assets, receivable_assets]})
        allocation = allocation[allocation["Amount"] > 0]
        
        if not allocation.empty:
            fig = px.pie(allocation, names="Type", values="Amount", hole=0.6, color_discrete_sequence=["#8ecae6", "#88d8b0", "#ffcc5c", "#d2b5e5"])
            fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), showlegend=True, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        else:
            st.info("Aset kosong.")

# =========================================================
# PAGE 2: CASHFLOW 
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
                    acc = st.selectbox("Akun", list(ACCOUNT_OPTIONS.keys()))
                    amt = st.number_input("Nominal (Rp)", min_value=0, step=100000, format="%d")
                
                note = st.selectbox("Kategori", ["Gaji", "Tunjangan", "Uang Makan", "Bulanan", "Biaya Admin Bank", "Lainnya"])
                if st.form_submit_button("Simpan Transaksi", type="primary", use_container_width=True):
                    if amt > 0:
                        data = {"username": USERNAME, "date": str(t_date), "type": t_type, "note": note, "amount": amt, "account": acc}
                        supabase.table("transactions").insert(data).execute()
                        st.success("Tersimpan!"); st.rerun()
                    else: st.error("Nominal tidak valid.")
                        
    with tab2:
        if not transactions.empty:
            hist = transactions.sort_values("date", ascending=False).copy()
            h_disp = hist.copy()
            h_disp["date"] = h_disp["date"].dt.strftime("%d %b %Y")
            h_disp["amount"] = h_disp["amount"].map(rupiah)
            st.dataframe(h_disp[["date", "type", "account", "note", "amount"]].rename(columns=lambda x: x.title()), use_container_width=True, hide_index=True)
            
            with st.expander("Hapus Transaksi"):
                hist["lbl"] = hist["date"].dt.strftime("%Y-%m-%d") + " | " + hist["type"] + " | " + hist["amount"].map(rupiah)
                opts = dict(zip(hist["id"], hist["lbl"]))
                sel_id = st.selectbox("Pilih data:", options=list(opts.keys()), format_func=lambda x: opts[x])
                if st.button("Hapus", type="primary"):
                    supabase.table("transactions").delete().eq("id", sel_id).execute()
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
            disp = []
            for _, r in latest.iterrows():
                ac_low = str(r["account"]).lower()
                cat = "Receivable" if "piutang" in ac_low else "Commodity" if "emas" in ac_low else "Investment" if "invest" in ac_low else ACCOUNT_OPTIONS.get(r["account"], "Liquid Cash")
                disp.append({"Akun": r["account"], "Kategori": cat, "Saldo": rupiah(r["balance"])})
            st.dataframe(pd.DataFrame(disp), use_container_width=True, hide_index=True)
            
            st.markdown("---")
            h_disp = assets.sort_values("date", ascending=False).copy()
            h_disp["date"] = h_disp["date"].dt.strftime("%d %b %Y")
            h_disp["balance"] = h_disp["balance"].map(rupiah)
            st.dataframe(h_disp[["date", "account", "balance"]].rename(columns=lambda x: x.title()), use_container_width=True, hide_index=True)
            
            with st.expander("Hapus Riwayat Aset"):
                assets["lbl"] = assets["date"].dt.strftime("%Y-%m-%d") + " | " + assets["account"] + " | " + assets["balance"].map(rupiah)
                opts = dict(zip(assets["id"], assets["lbl"]))
                sel_id = st.selectbox("Pilih data:", options=list(opts.keys()), format_func=lambda x: opts[x])
                if st.button("Hapus", type="primary"):
                    supabase.table("assets").delete().eq("id", sel_id).execute()
                    st.rerun()
        else:
            st.info("Belum ada data aset.")
            
    with tab2:
        with st.container(border=True):
            with st.form("asset_form"):
                c1, c2, c3 = st.columns(3)
                with c1: a_date = st.date_input("Tanggal", value=date.today())
                gabungan = list(set(list(ACCOUNT_OPTIONS.keys()) + (assets["account"].unique().tolist() if not assets.empty else [])))
                with c2: a_acc = st.selectbox("Akun / Instrumen", gabungan)
                with c3: a_bal = st.number_input("Saldo Akhir", min_value=0, step=100000)
                
                if st.form_submit_button("Simpan Snapshot", type="primary", use_container_width=True):
                    supabase.table("assets").insert({"username": USERNAME, "date": str(a_date), "account": a_acc, "balance": a_bal}).execute()
                    st.success("Tersimpan!"); st.rerun()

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
                tgt, cur, uni = float(g["target"]), float(g["current"]), g.get("unit", "Rp")
                prog = min(max((cur / tgt) if tgt > 0 else 0, 0), 1)
                ftgt, fcur = (f"{tgt:,.2f} gr", f"{cur:,.2f} gr") if uni == "Gram" else (rupiah(tgt), rupiah(cur))
                
                with cols[i % 3]:
                    with st.container(border=True):
                        st.markdown(f"<div style='font-size:1.1rem; font-weight:700; color:#0f172a;'>{g['goal']}</div>", unsafe_allow_html=True)
                        st.markdown(f"<div style='font-size:1.8rem; font-weight:800; margin:10px 0; color:#3b82f6;'>{prog*100:.1f}%</div>", unsafe_allow_html=True)
                        st.progress(prog)
                        st.markdown(f"<div style='font-size:0.85rem; color:#64748b;'>{fcur} / {ftgt}</div>", unsafe_allow_html=True)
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
                        if add_a != 0:
                            old = latest_g[latest_g["goal"] == sel_g].iloc[0]
                            supabase.table("goals").insert({"username": USERNAME, "goal": sel_g, "target": float(old["target"]), "current": float(old["current"])+add_a, "unit": old["unit"]}).execute()
                            st.rerun()
            with t_new:
                with st.form("new_g"):
                    c1, c2, c3, c4 = st.columns([3,1,2,2])
                    with c1: g_nm = st.text_input("Nama Target")
                    with c2: g_un = st.selectbox("Satuan", ["Rp", "Gram"])
                    with c3: g_tg = st.number_input("Target Angka", min_value=0.0, step=1.0)
                    with c4: g_cr = st.number_input("Terkumpul", min_value=0.0, step=1.0)
                    if st.form_submit_button("Simpan", type="primary", use_container_width=True):
                        if g_nm and g_tg > 0:
                            supabase.table("goals").insert({"username": USERNAME, "goal": g_nm, "target": g_tg, "current": g_cr, "unit": g_un}).execute()
                            st.rerun()
        else:
            with st.form("init_g"):
                c1, c2, c3, c4 = st.columns([3,1,2,2])
                with c1: g_nm = st.text_input("Nama Target")
                with c2: g_un = st.selectbox("Satuan", ["Rp", "Gram"])
                with c3: g_tg = st.number_input("Target Angka", min_value=0.0, step=1.0)
                with c4: g_cr = st.number_input("Terkumpul", min_value=0.0, step=1.0)
                if st.form_submit_button("Buat Target Pertama", type="primary", use_container_width=True):
                    if g_nm and g_tg > 0:
                        supabase.table("goals").insert({"username": USERNAME, "goal": g_nm, "target": g_tg, "current": g_cr, "unit": g_un}).execute()
                        st.rerun()
