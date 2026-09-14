import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date
from supabase import create_client, Client
import bcrypt
from streamlit_cookies_controller import CookieController
import time

# =========================================================
# CONFIG & CSS
# =========================================================
st.set_page_config(page_title="Finance.Hub", page_icon="💰", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
    <style>
        .stApp { background-color: #f8fafc; font-family: 'Inter', sans-serif; }
        .main .block-container { max-width: 1250px; padding-top: 1.5rem; padding-bottom: 3rem; }
        section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #e2e8f0; }
        div[data-testid="stMetric"] { background: linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%); border: 1px solid #e2e8f0; padding: 20px 15px !important; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); }
        div[data-testid="stMetricLabel"] { color: #64748b; font-size: 0.85rem !important; font-weight: 700; text-transform: uppercase; white-space: nowrap !important; }
        div[data-testid="stMetricValue"] { color: #0f172a; font-weight: 800; font-size: 1.6rem !important; margin-top: 5px; white-space: nowrap !important; }
        .stButton > button { border-radius: 8px; font-weight: 600; border: 1px solid #cbd5e1; }
        .stButton > button[kind="primary"] { background-color: #0f172a; color: white; border: none; }
        h1, h2, h3 { color: #0f172a; font-weight: 800; }
        .muted-text { color: #64748b; font-size: 0.95rem; margin-bottom: 20px; }
    </style>
    """, unsafe_allow_html=True
)

# =========================================================
# DATABASE & AUTHENTICATION
# =========================================================
controller = CookieController()

@st.cache_resource
def init_connection() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

supabase = init_connection()

if "username" not in st.session_state:
    st.session_state.username = None

cookie_user = controller.get('username')

if st.session_state.username is None and cookie_user is not None:
    st.session_state.username = cookie_user
    st.rerun()

if not st.session_state.username:
    st.markdown("""<div style="text-align:center; margin-top:5vh;">
        <h1 style="font-size:3rem; color:#0f172a;">Finance<span style="color:#3b82f6;">.Hub</span></h1>
        <p class="muted-text">Wealth Management System</p>
    </div>""", unsafe_allow_html=True)
    
    col_l, col_m, col_r = st.columns([1,2,1])
    with col_m:
        with st.container(border=True):
            tab_login, tab_reg, tab_demo = st.tabs(["🔒 Login", "📝 Daftar Baru", "👀 Coba Demo"])
            
            with tab_login:
                log_usr = st.text_input("Username", key="log_u").strip().lower()
                log_pwd = st.text_input("Password", type="password", key="log_p")
                if st.button("Masuk", type="primary", use_container_width=True):
                    if log_usr and log_pwd:
                        try:
                            res = supabase.table("users").select("password").eq("username", log_usr).execute()
                            if res.data:
                                stored_hash = res.data[0]["password"].encode('utf-8')
                                if bcrypt.checkpw(log_pwd.encode('utf-8'), stored_hash):
                                    # SINKRONISASI DIPERBAIKI
                                    st.session_state.username = log_usr
                                    controller.set('username', log_usr, max_age=604800)
                                    time.sleep(0.5) # Beri jeda 0.5 detik agar browser menyimpan cookie
                                    st.rerun()
                                else:
                                    st.error("Password salah!")
                            else:
                                st.error("Username tidak ditemukan.")
                        except Exception as e:
                            st.error("Gagal terhubung ke database. Silakan coba beberapa saat lagi.")
            
            with tab_reg:
                reg_usr = st.text_input("Username Baru", key="reg_u").strip().lower()
                reg_pwd = st.text_input("Password Baru", type="password", key="reg_p")
                if st.button("Buat Akun", type="primary", use_container_width=True):
                    if reg_usr and reg_pwd:
                        try:
                            check = supabase.table("users").select("username").eq("username", reg_usr).execute()
                            if check.data:
                                st.error("Username sudah terpakai, pilih yang lain.")
                            else:
                                hashed = bcrypt.hashpw(reg_pwd.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                                supabase.table("users").insert({"username": reg_usr, "password": hashed}).execute()
                                st.success("Akun berhasil dibuat! Silakan Login.")
                        except Exception as e:
                            st.error("Gagal membuat akun. Periksa koneksi Anda.")
                    else:
                        st.error("Isi semua kolom.")
                        
            with tab_demo:
                st.markdown("<div style='text-align:center; padding: 10px 0;'>", unsafe_allow_html=True)
                st.markdown("### Penasaran dengan isinya?")
                st.caption("Jelajahi fitur lengkap Finance.Hub menggunakan data simulasi tanpa perlu membuat akun.")
                st.write("")
                if st.button("Masuk ke Halaman Demo", type="primary", use_container_width=True):
                    st.session_state.username = "demo_finance"
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

USERNAME = st.session_state.username

# =========================================================
# DATA LOADERS & HELPERS
# =========================================================
def rupiah(value):
    if pd.isna(value) or value is None: return "Rp 0"
    return f"Rp {float(value):,.0f}".replace(",", ".")

def fetch_table(table_name, date_col=None):
    try:
        res = supabase.table(table_name).select("*").eq("username", USERNAME).execute()
        df = pd.DataFrame(res.data)
        if date_col and not df.empty: df[date_col] = pd.to_datetime(df[date_col])
        return df
    except Exception as e:
        st.warning(f"Gagal memuat data dari {table_name}.")
        return pd.DataFrame() # Mengembalikan DataFrame kosong agar aplikasi tidak crash

transactions = fetch_table("transactions", "date")
assets = fetch_table("assets", "date")
goals = fetch_table("goals")
accounts_data = fetch_table("accounts")

USER_ACCOUNTS = dict(zip(accounts_data["account_name"], accounts_data["account_type"])) if not accounts_data.empty else {}
ACCOUNT_CATEGORIES = ["Liquid Cash", "Investment", "Commodity", "Receivable", "Debt (Utang)"]

def latest_asset_balances(assets_df):
    if assets_df.empty: return pd.DataFrame(columns=["account", "balance"])
    if "created_at" in assets_df.columns:
        assets_df["created_at"] = pd.to_datetime(assets_df["created_at"])
        sorted_df = assets_df.sort_values(by=["date", "created_at"])
    else:
        sorted_df = assets_df.sort_values(by=["date"])
    latest = sorted_df.drop_duplicates(subset=["account"], keep="last")
    return latest[["account", "balance"]]

# =========================================================
# FASE ONBOARDING
# =========================================================
if not USER_ACCOUNTS:
    st.markdown("""<div style="text-align:center; margin-top:5vh;">
        <h2 style="color:#0f172a;">Langkah Pertama: Setup Akun Aset</h2>
        <p class="muted-text">Anda belum memiliki dompet atau rekening. Tambahkan minimal satu akun untuk mulai menggunakan dashboard.</p>
    </div>""", unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        with st.container(border=True):
            with st.form("onboarding_form"):
                new_acc_name = st.text_input("Nama Akun (Misal: BCA, Bibit, Dompet)")
                new_acc_type = st.selectbox("Jenis Aset", ACCOUNT_CATEGORIES)
                if st.form_submit_button("Simpan & Mulai", type="primary", use_container_width=True):
                    if new_acc_name:
                        try:
                            supabase.table("accounts").insert({"username": USERNAME, "account_name": new_acc_name.strip(), "account_type": new_acc_type}).execute()
                            st.rerun()
                        except Exception as e:
                            st.error("Gagal menyimpan akun.")
                    else:
                        st.error("Nama akun wajib diisi.")
    st.stop()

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
        controller.remove('username')
        time.sleep(0.5) # Beri jeda agar browser menghapus cookie sepenuhnya
        st.session_state.username = None
        st.rerun()

# =========================================================
# PAGE 1: OVERVIEW
# =========================================================
if page == "📊 Overview":
    st.markdown("<div><h1 style='margin:0; font-size:2.2rem;'>Executive Summary</h1><div class='muted-text'>Posisi kekayaan dan arus kas Anda.</div></div>", unsafe_allow_html=True)

    latest_assets = latest_asset_balances(assets)
    total_assets = latest_assets["balance"].sum() if not latest_assets.empty else 0
    liquid, invest, commodity, receivable = 0, 0, 0, 0

    if not latest_assets.empty:
        for _, row in latest_assets.iterrows():
            acc_name = row["account"]
            bal = float(row["balance"])
            ctype = USER_ACCOUNTS.get(acc_name, "Liquid Cash")
            
            if ctype == "Investment": invest += bal
            elif ctype == "Commodity": commodity += bal
            elif ctype == "Receivable": receivable += bal
            elif ctype == "Liquid Cash": liquid += bal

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
    c2.metric("Liquid Cash", rupiah(liquid))
    c3.metric("Invest & Commodity", rupiah(invest + commodity))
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
        allocation = pd.DataFrame({"Type": ["Liquid Cash", "Investment", "Commodity", "Receivable"], "Amount": [liquid, invest, commodity, receivable]})
        allocation = allocation[allocation["Amount"] > 0]
        
        if not allocation.empty:
            fig = px.pie(allocation, names="Type", values="Amount", hole=0.6, color_discrete_sequence=["#8ecae6", "#88d8b0", "#ffcc5c", "#d2b5e5"])
            fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), showlegend=True, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        else:
            st.info("Aset kosong.")
    
    st.markdown("---")
    st.markdown("### 📈 Performa & Pertumbuhan Kekayaan")
    st.caption("Melacak seberapa besar nilai aset Anda berkembang (Capital Gain) atau menyusut (Capital Loss) dari modal awal.")
    
    tot_income = transactions[transactions["type"] == "Income"]["amount"].sum() if not transactions.empty else 0
    tot_expense = transactions[transactions["type"] == "Expense"]["amount"].sum() if not transactions.empty else 0
    net_cashflow = tot_income - tot_expense  
    selisih = total_assets - net_cashflow    
    
    r1, r2, r3 = st.columns(3)
    r1.metric("Modal Bersih (Net Cashflow)", rupiah(net_cashflow))
    r2.metric("Nilai Aset Terkini (Fisik)", rupiah(total_assets))
    
    delta_stat = "Stagnan" if selisih == 0 else ("Pertumbuhan (Gain/Bunga)" if selisih > 0 else "Penurunan (Loss/Susut)")
    r3.metric("Growth / Capital Gain", rupiah(selisih), delta=delta_stat, delta_color="off" if selisih == 0 else ("normal" if selisih > 0 else "inverse"))
    
    if selisih > 0:
        st.success("🚀 **Aset Anda Bertumbuh!** Selisih positif ini menandakan adanya keuntungan investasi (capital gain), bagi hasil, bunga bank, atau apresiasi nilai aset.")
    elif selisih < 0:
        st.warning("📉 **Aset Menyusut atau Bocor!** Nilai fisik lebih rendah dari modal. Ini biasanya karena harga investasi turun (capital loss), depresiasi, biaya admin, atau pengeluaran tak tercatat.")
    else:
        st.info("⚖️ **Nilai Aset Stagnan.** Saldo fisik saat ini persis sama dengan perputaran uang masuk-keluar Anda.")

# =========================================================
# PAGE 2: CASHFLOW 
# =========================================================
elif page == "💸 Cashflow":
    st.markdown("<div><h1 style='margin:0; font-size:2.2rem;'>Cashflow Management</h1><div class='muted-text'>Catat pemasukan dan pengeluaran.</div></div>", unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["📝 Catat Transaksi", "📋 Laporan & Histori"])
    
    with tab1:
        with st.container(border=True):
            st.markdown("### Input Mutasi Baru")
            with st.form("transaction_form"):
                col1, col2 = st.columns(2)
                with col1:
                    t_date = st.date_input("Tanggal", value=date.today())
                    t_type = st.selectbox("Jenis", ["Income", "Expense"])
                with col2:
                    acc = st.selectbox("Akun", list(USER_ACCOUNTS.keys()))
                    amt = st.number_input("Nominal (Rp)", min_value=0, step=100000, format="%d")
                
                note = st.selectbox("Kategori", ["Gaji", "Tunjangan", "Uang Makan", "Bulanan", "Biaya Admin Bank", "Lainnya"])
                if st.form_submit_button("Simpan Transaksi", type="primary", use_container_width=True):
                    if amt > 0:
                        try:
                            supabase.table("transactions").insert({"username": USERNAME, "date": str(t_date), "type": t_type, "note": note, "amount": amt, "account": acc}).execute()
                            st.success("Tersimpan!")
                            st.rerun()
                        except Exception as e:
                            st.error("Gagal menyimpan transaksi. Periksa koneksi.")
                        
    with tab2:
        if not transactions.empty:
            hist = transactions.sort_values("date", ascending=False).copy()
            h_disp = hist.copy()
            h_disp["date"] = h_disp["date"].dt.strftime("%d %b %Y")
            h_disp["amount"] = h_disp["amount"].map(rupiah)
            st.dataframe(h_disp[["date", "type", "account", "note", "amount"]], use_container_width=True, hide_index=True)
            
            with st.expander("🗑️ Hapus Transaksi"):
                hist["lbl"] = hist["date"].dt.strftime("%Y-%m-%d") + " | " + hist["type"] + " | " + hist["amount"].map(rupiah)
                opts = dict(zip(hist["id"], hist["lbl"]))
                sel_id = st.selectbox("Pilih data:", options=list(opts.keys()), format_func=lambda x: opts[x])
                if st.button("Hapus", type="primary"):
                    try:
                        supabase.table("transactions").delete().eq("id", sel_id).execute()
                        st.rerun()
                    except Exception as e:
                        st.error("Gagal menghapus transaksi.")
        else:
            st.info("Belum ada transaksi.")

# =========================================================
# PAGE 3: ASSETS
# =========================================================
elif page == "🏦 Assets":
    st.markdown("<div><h1 style='margin:0; font-size:2.2rem;'>Asset Snapshot & Settings</h1><div class='muted-text'>Perbarui saldo dan kelola sumber aset.</div></div>", unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["💼 Posisi Terkini", "🔄 Update Saldo", "⚙️ Kelola Daftar Akun"])
    
    with tab1:
        latest = latest_asset_balances(assets)
        if not latest.empty:
            disp = [{"Akun": r["account"], "Kategori": USER_ACCOUNTS.get(r["account"], "Lainnya"), "Saldo": rupiah(r["balance"])} for _, r in latest.iterrows()]
            st.dataframe(pd.DataFrame(disp), use_container_width=True, hide_index=True)
            
            st.markdown("---")
            h_disp = assets.sort_values("date", ascending=False).copy()
            h_disp["date"] = h_disp["date"].dt.strftime("%d %b %Y")
            h_disp["balance"] = h_disp["balance"].map(rupiah)
            st.dataframe(h_disp[["date", "account", "balance"]], use_container_width=True, hide_index=True)
            
            with st.expander("🗑️ Hapus Riwayat Aset"):
                assets["lbl"] = assets["date"].dt.strftime("%Y-%m-%d") + " | " + assets["account"] + " | " + assets["balance"].map(rupiah)
                opts = dict(zip(assets["id"], assets["lbl"]))
                sel_id = st.selectbox("Pilih data snapshot yang akan dihapus:", options=list(opts.keys()), format_func=lambda x: opts[x])
                if st.button("Hapus Aset", type="primary"):
                    try:
                        supabase.table("assets").delete().eq("id", sel_id).execute()
                        st.rerun()
                    except Exception as e:
                        st.error("Gagal menghapus riwayat aset.")
        else:
            st.info("Belum ada rekam jejak saldo.")
            
    with tab2:
        with st.container(border=True):
            with st.form("asset_form"):
                c1, c2, c3 = st.columns(3)
                with c1: a_date = st.date_input("Tanggal", value=date.today())
                with c2: a_acc = st.selectbox("Akun", list(USER_ACCOUNTS.keys()))
                with c3: a_bal = st.number_input("Saldo Akhir", min_value=0, step=100000)
                
                if st.form_submit_button("Simpan Snapshot", type="primary", use_container_width=True):
                    is_new_account = True
                    if not assets.empty and a_acc in assets["account"].values:
                        is_new_account = False
                        
                    try:
                        supabase.table("assets").insert({"username": USERNAME, "date": str(a_date), "account": a_acc, "balance": a_bal}).execute()
                        
                        if is_new_account and a_bal > 0:
                            supabase.table("transactions").insert({
                                "username": USERNAME, 
                                "date": str(a_date), 
                                "type": "Income", 
                                "note": "Saldo Awal", 
                                "amount": a_bal, 
                                "account": a_acc
                            }).execute()
                            st.success(f"Sistem pintar aktif! Saldo {a_acc} otomatis disinkronkan ke Cashflow.")
                        else:
                            st.success("Snapshot berhasil diperbarui!")
                        st.rerun()
                    except Exception as e:
                        st.error("Gagal menyimpan snapshot saldo.")
                    
    with tab3:
        st.markdown("### Daftar Akun Aset Anda")
        st.dataframe(accounts_data[["account_name", "account_type"]].rename(columns={"account_name":"Nama Akun", "account_type":"Kategori"}), hide_index=True, use_container_width=True)
        
        with st.expander("+ Tambah Akun Baru"):
            with st.form("add_acc_form"):
                n_name = st.text_input("Nama Akun Baru")
                n_type = st.selectbox("Kategori Aset", ACCOUNT_CATEGORIES)
                if st.form_submit_button("Simpan Akun", type="primary"):
                    if n_name:
                        try:
                            supabase.table("accounts").insert({"username": USERNAME, "account_name": n_name.strip(), "account_type": n_type}).execute()
                            st.rerun()
                        except Exception as e:
                            st.error("Gagal menambahkan akun. Pastikan nama tidak duplikat.")

# =========================================================
# PAGE 4: GOALS
# =========================================================
elif page == "🎯 Goals":
    st.markdown("<div><h1 style='margin:0; font-size:2.2rem;'>Financial Goals</h1><div class='muted-text'>Alokasikan kekayaan Anda.</div></div>", unsafe_allow_html=True)
    
    latest_a = latest_asset_balances(assets)
    tot_rp = latest_a["balance"].sum() if not latest_a.empty else 0
    latest_g = goals.drop_duplicates(subset=["goal"], keep="last") if not goals.empty else pd.DataFrame()
    tot_alloc = latest_g[latest_g["unit"] == "Rp"]["current"].sum() if not latest_g.empty else 0
    unalloc = tot_rp - tot_alloc

    c1, c2, c3 = st.columns(3)
    c1.metric("Kekayaan Tersedia", rupiah(tot_rp))
    c2.metric("Teralokasi ke Target", rupiah(tot_alloc))
    c3.metric("Belum Dialokasikan", rupiah(unalloc), delta="Over-allocated!" if unalloc < 0 else "Aman", delta_color="inverse" if unalloc < 0 else "normal")
    
    st.write("---")
    
    # 🌟 TAMBAHAN TAB BARU: Simulasi Target
    tab1, tab2, tab3 = st.tabs(["🚀 Progres", "⚙️ Kelola Target", "📈 Simulasi Target"])
    
    with tab1:
        if not latest_g.empty:
            cols = st.columns(3)
            for i, (_, g) in enumerate(latest_g.iterrows()):
                tgt, cur, uni = float(g["target"]), float(g["current"]), g.get("unit", "Rp")
                prog = min(max((cur / tgt) if tgt > 0 else 0, 0), 1)
                ftgt, fcur = (f"{tgt:,.2f} gr", f"{cur:,.2f} gr") if uni == "Gram" else (rupiah(tgt), rupiah(cur))
                
                with cols[i % 3]:
                    with st.container(border=True):
                        st.markdown(f"<div style='font-size:1.1rem; font-weight:700;'>{g['goal']}</div><div style='font-size:1.8rem; font-weight:800; color:#3b82f6;'>{prog*100:.1f}%</div>", unsafe_allow_html=True)
                        st.progress(prog)
                        st.markdown(f"<div style='font-size:0.85rem; color:#64748b;'>{fcur} / {ftgt}</div>", unsafe_allow_html=True)
        else:
            st.info("Belum ada target.")
            
    with tab2:
        if not latest_g.empty:
            with st.form("upd_g"):
                c1, c2 = st.columns(2)
                with c1: sel_g = st.selectbox("Pilih Target", latest_g["goal"].tolist())
                with c2: add_a = st.number_input("Nominal Tambahan (Bisa Minus)", step=1.0)
                if st.form_submit_button("Update Progres", type="primary"):
                    if add_a != 0:
                        try:
                            old = latest_g[latest_g["goal"] == sel_g].iloc[0]
                            supabase.table("goals").insert({"username": USERNAME, "goal": sel_g, "target": float(old["target"]), "current": float(old["current"])+add_a, "unit": old["unit"]}).execute()
                            st.rerun()
                        except Exception as e:
                            st.error("Gagal mengupdate progres target.")
            
            with st.expander("🗑️ Hapus Target"):
                sel_del_g = st.selectbox("Pilih Target untuk Dihapus:", latest_g["goal"].tolist())
                if st.button("Hapus Keseluruhan Target", type="primary"):
                    try:
                        supabase.table("goals").delete().eq("username", USERNAME).eq("goal", sel_del_g).execute()
                        st.rerun()
                    except Exception as e:
                        st.error("Gagal menghapus target.")
        
        with st.expander("+ Buat Target Baru"):
            with st.form("new_g"):
                c1, c2, c3, c4 = st.columns([3,1,2,2])
                with c1: g_nm = st.text_input("Nama Target")
                with c2: g_un = st.selectbox("Satuan", ["Rp", "Gram"])
                with c3: g_tg = st.number_input("Target Angka", min_value=0.0, step=1.0)
                with c4: g_cr = st.number_input("Terkumpul", min_value=0.0, step=1.0)
                if st.form_submit_button("Simpan", type="primary"):
                    if g_nm and g_tg > 0:
                        try:
                            supabase.table("goals").insert({"username": USERNAME, "goal": g_nm, "target": g_tg, "current": g_cr, "unit": g_un}).execute()
                            st.rerun()
                        except Exception as e:
                            st.error("Gagal menyimpan target baru.")
                            
    # 🌟 LOGIKA SIMULASI KETERCAPAIAN TARGET
    with tab3:
        if not latest_g.empty:
            st.markdown("### Kalkulator Proyeksi Waktu")
            
            sim_goal_name = st.selectbox("Pilih Target yang ingin dihitung:", latest_g["goal"].tolist(), key="sim_select")
            selected_goal = latest_g[latest_g["goal"] == sim_goal_name].iloc[0]
            
            tgt = float(selected_goal["target"])
            cur = float(selected_goal["current"])
            uni = selected_goal.get("unit", "Rp")
            sisa = tgt - cur
            
            if sisa <= 0:
                st.success("🎉 Luar biasa! Target ini sudah tercapai sepenuhnya.")
            else:
                st.write(f"Sisa yang harus dikumpulkan: **{rupiah(sisa) if uni == 'Rp' else f'{sisa:,.2f} gr'}**")
                
                sim_method = st.radio("Metode Proyeksi:", ["📝 Manual (Tentukan nominal tabungan)", "🤖 Otomatis (Rata-rata historis Cashflow)"], horizontal=True)
                
                est_saving = 0
                
                # 1. JIKA METODE MANUAL
                if "Manual" in sim_method:
                    est_saving = st.number_input(f"Kemampuan menabung per bulan ({'Rp' if uni == 'Rp' else 'Gram'})", min_value=0.0, step=100000.0 if uni == "Rp" else 1.0)
                
                # 2. JIKA METODE OTOMATIS
                else:
                    if not transactions.empty:
                        hist_period = st.selectbox("Ambil data rata-rata dari:", ["3 Bulan Terakhir", "6 Bulan Terakhir", "Semua Data Historis"])
                        
                        df_t = transactions.copy()
                        df_t["month_period"] = df_t["date"].dt.to_period("M")
                        curr_period = pd.Period(date.today().strftime('%Y-%m'), freq='M')
                        
                        # Filter bulan
                        if "3" in hist_period:
                            df_t = df_t[df_t["month_period"] >= (curr_period - 3)]
                        elif "6" in hist_period:
                            df_t = df_t[df_t["month_period"] >= (curr_period - 6)]
                            
                        # Hitung (Income - Expense) per bulan
                        if not df_t.empty:
                            monthly_summary = df_t.groupby(["month_period", "type"])["amount"].sum().unstack(fill_value=0)
                            for c in ["Income", "Expense"]:
                                if c not in monthly_summary.columns: monthly_summary[c] = 0
                            
                            monthly_summary["Saving"] = monthly_summary["Income"] - monthly_summary["Expense"]
                            avg_saving = float(monthly_summary["Saving"].mean())
                        else:
                            avg_saving = 0
                            
                        if avg_saving <= 0:
                            st.warning("⚠️ Rata-rata tabungan bulanan Anda di periode ini Negatif/Nol. Target tidak akan tercapai tanpa mengubah gaya hidup.")
                        else:
                            st.info(f"💡 Sistem mendeteksi rata-rata tabungan Anda adalah **{rupiah(avg_saving)} / bulan**.")
                            
                            # Jika target berbentuk Emas (Gram), minta pengguna input asumsi harga emas saat ini
                            if uni == "Gram":
                                asumsi_emas = st.number_input("Asumsi Harga Emas Saat Ini (Rp/Gram) untuk konversi:", value=1200000, step=10000)
                                est_saving = avg_saving / asumsi_emas
                                st.write(f"*(Setara dengan menabung **{est_saving:.2f} gram** / bulan)*")
                            else:
                                est_saving = avg_saving
                    else:
                        st.error("Anda belum memiliki histori transaksi yang cukup di menu Cashflow.")
                
                # HASIL KALKULASI
                if est_saving > 0:
                    import math
                    months_needed = sisa / est_saving
                    months_ceil = math.ceil(months_needed)
                    
                    # Tambahkan bulan ke tanggal hari ini menggunakan pandas DateOffset
                    est_date = pd.Timestamp(date.today()) + pd.DateOffset(months=months_ceil)
                    
                    st.markdown(f"""
                    <div style='padding: 20px; background: linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%); border: 1px solid #e2e8f0; border-radius: 12px; margin-top: 15px;'>
                        <h4 style='margin-top:0; color:#0f172a;'>📅 Estimasi Tercapai</h4>
                        <div style='font-size:1.1rem; color:#64748b;'>Anda membutuhkan sekitar <b style='color:#3b82f6;'>{months_ceil} bulan</b> (tepatnya {months_needed:.1f} bulan).</div>
                        <div style='font-size:1.3rem; margin-top:10px;'>Target akan tercapai pada: <b>{est_date.strftime('%B %Y')}</b></div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Buat minimal satu target finansial terlebih dahulu untuk menggunakan fitur ini.")
