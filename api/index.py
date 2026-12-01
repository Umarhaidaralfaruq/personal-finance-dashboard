import os
import calendar
import hashlib
from collections import defaultdict
from datetime import date, datetime
from typing import List, Optional
import bcrypt
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client

app = FastAPI(title="SisaGaji API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

ADMIN_EMAIL = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
INV_TYPES = ("Investment", "Gold (Emas)", "Commodity")

def get_admin_token() -> str:
    if not ADMIN_EMAIL:
        return ""
    return hashlib.sha256(f"{ADMIN_EMAIL}:{SUPABASE_KEY}".encode("utf-8")).hexdigest()

def verify_admin(x_admin_token: Optional[str]):
    expected = get_admin_token()
    if not expected or x_admin_token != expected:
        raise HTTPException(status_code=403, detail="Akses ditolak. Khusus Admin.")

# ================= MODELS =================
class AuthRequest(BaseModel):
    username: str
    password: str

class SettingsRequest(BaseModel):
    username: str
    salary_amount: float = 0
    monthly_budget: float = 3000000
    payday_day: int = 25
    protected_fund: float = 0
    checkin_interval: int = 10

class AccountRequest(BaseModel):
    username: str
    account_name: str
    account_type: str = "Liquid Cash"
    balance: float
    cost_basis: Optional[float] = None
    gold_grams: Optional[float] = 0

class FixedExpenseRequest(BaseModel):
    username: str
    name: str
    amount: float
    due_day: int
    status: str = "unpaid"

class CashflowRequest(BaseModel):
    username: str
    flow_date: Optional[str] = None
    flow_type: str  # 'income', 'expense', 'investment'
    description: str
    amount: float
    account_id: Optional[int] = None

class GoalRequest(BaseModel):
    username: str
    name: str
    target_amount: float
    current_amount: float = 0
    deadline: Optional[str] = None

class GoalUpdateRequest(BaseModel):
    current_amount: float

class AccountBalanceUpdate(BaseModel):
    id: int
    account_name: str
    balance: float
    topup: float = 0
    gold_grams: Optional[float] = None

class CheckinRequest(BaseModel):
    username: str
    accounts: List[AccountBalanceUpdate]
    known_income: float = 0
    known_expenses: float = 0

# ================= HELPERS =================
def calc_days_to_payday(payday_day: int) -> int:
    today = date.today()
    year, month = today.year, today.month
    last_day_this_month = calendar.monthrange(year, month)[1]
    target_day = min(max(1, payday_day), last_day_this_month)
    next_payday = date(year, month, target_day)

    if next_payday <= today:
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1
        last_day_next = calendar.monthrange(year, month)[1]
        next_payday = date(year, month, min(max(1, payday_day), last_day_next))

    return max(1, (next_payday - today).days)

# ================= AUTH =================
@app.get("/")
def health_check():
    return {"status": "SisaGaji API is running"}

@app.post("/api/login")
def login(req: AuthRequest):
    usr = req.username.strip().lower()
    res = supabase.table("users").select("password").eq("username", usr).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Username/Email tidak ditemukan.")
    if bcrypt.checkpw(req.password.encode("utf-8"), res.data[0]["password"].encode("utf-8")):
        is_admin = bool(ADMIN_EMAIL and usr == ADMIN_EMAIL)
        return {
            "status": "success",
            "username": usr,
            "is_admin": is_admin,
            "admin_token": get_admin_token() if is_admin else ""
        }
    raise HTTPException(status_code=401, detail="Password salah!")

@app.post("/api/register")
def register(req: AuthRequest):
    usr = req.username.strip().lower()
    if supabase.table("users").select("username").eq("username", usr).execute().data:
        raise HTTPException(status_code=400, detail="Username sudah terpakai.")
    hashed = bcrypt.hashpw(req.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    supabase.table("users").insert({"username": usr, "password": hashed}).execute()
    return {"status": "success", "message": "Akun berhasil dibuat!"}

# ================= DASHBOARD & CALCULATIONS =================
@app.get("/api/sg/dashboard/{username}")
def get_dashboard(username: str):
    settings_res = supabase.table("sg_settings").select("*").eq("username", username).execute().data
    accounts = supabase.table("sg_accounts").select("*").eq("username", username).order("id").execute().data
    fixed_expenses = supabase.table("sg_fixed_expenses").select("*").eq("username", username).order("due_day").execute().data
    goals = supabase.table("sg_goals").select("*").eq("username", username).order("id").execute().data
    checkins = supabase.table("sg_checkins").select("*").eq("username", username).order("created_at", desc=True).execute().data
    cashflows = supabase.table("sg_cashflows").select("*").eq("username", username).order("flow_date", desc=True).execute().data

    is_onboarded = len(settings_res) > 0 and len(accounts) > 0
    settings = settings_res[0] if settings_res else {
        "username": username, "salary_amount": 0, "monthly_budget": 3000000,
        "payday_day": 25, "protected_fund": 0, "checkin_interval": 10,
        "cycle_start_date": date.today().isoformat()
    }

    # 1. Klasifikasi Aset
    liquid_balance = sum(float(a["balance"]) for a in accounts if (a.get("account_type") or "Liquid Cash") == "Liquid Cash")
    invest_balance = sum(float(a["balance"]) for a in accounts if a.get("account_type") in INV_TYPES)
    receivable_balance = sum(float(a["balance"]) for a in accounts if a.get("account_type") == "Receivable")
    debt_balance = sum(float(a["balance"]) for a in accounts if a.get("account_type") == "Debt (Utang)")

    non_liquid_balance = invest_balance + receivable_balance
    total_balance = liquid_balance + non_liquid_balance - debt_balance

    invest_cost_basis = sum(
        float(a.get("cost_basis") if a.get("cost_basis") is not None else a["balance"])
        for a in accounts if a.get("account_type") in INV_TYPES
    )
    total_market_gain = invest_balance - invest_cost_basis

    # 2. Dana Operasional (Budget-Based: dikurangi Tagihan, Arus Kas Besar Keluar, & Belanja Check-in siklus ini)
    cycle_start = settings.get("cycle_start_date") or date.today().isoformat()
    cycle_reset_at = settings.get("cycle_reset_at")
    monthly_budget = float(settings.get("monthly_budget") or 0)
    total_fixed_cycle = sum(float(f["amount"]) for f in fixed_expenses)
    unpaid_fixed = sum(float(f["amount"]) for f in fixed_expenses if f["status"] == "unpaid")

    if cycle_reset_at:
        cycle_large_expenses = sum(
            float(cf["amount"]) for cf in cashflows
            if cf["flow_type"] == "expense" and str(cf.get("created_at") or "") > str(cycle_reset_at)
        )
        cycle_checkin_spending = sum(
            max(0.0, float(c.get("estimated_spending") or 0)) for c in checkins
            if str(c.get("created_at") or "") > str(cycle_reset_at)
        )
    else:
        cycle_large_expenses = sum(
            float(cf["amount"]) for cf in cashflows
            if cf["flow_type"] == "expense" and str(cf["flow_date"]) >= str(cycle_start)
        )
        cycle_checkin_spending = sum(
            max(0.0, float(c.get("estimated_spending") or 0)) for c in checkins
            if str(c["checkin_date"]) >= str(cycle_start)
        )

    used_operational = total_fixed_cycle + cycle_large_expenses + cycle_checkin_spending
    operational_fund = monthly_budget - used_operational
    days_to_payday = calc_days_to_payday(int(settings.get("payday_day") or 25))

    # 3. Safe to Spend (Pengguna awal / < 2 check-in: dibagi 30 hari, bukan sisa hari mepet gajian)
    is_initial_mode = len(checkins) < 2
    divisor = 30 if is_initial_mode else max(1, days_to_payday)
    safe_to_spend = max(0.0, operational_fund / divisor)

    # 4. Aset Tersedia untuk Goals
    goal_reserve = sum(float(g["current_amount"]) for g in goals)
    available_for_goals = max(0.0, total_balance)
    unallocated_assets = available_for_goals - goal_reserve
    goal_over_allocated = goal_reserve > available_for_goals

    # 5. Unreconciled summary (untuk info di halaman Check-in)
    unrec_income = sum(float(cf["amount"]) for cf in cashflows if not cf.get("is_reconciled") and cf["flow_type"] == "income")
    unrec_expense = sum(float(cf["amount"]) for cf in cashflows if not cf.get("is_reconciled") and cf["flow_type"] == "expense")
    unrec_fixed_paid = sum(float(f["amount"]) for f in fixed_expenses if f["status"] == "paid" and not f.get("reconciled"))

    # 6. Evaluasi Financial Health
    health_status = "Baru Mulai"
    daily_est_spending = 0.0
    projected_end_balance = liquid_balance - unpaid_fixed

    if len(checkins) >= 2:
        latest = checkins[0]
        prev = checkins[1]
        d1 = datetime.strptime(latest["checkin_date"], "%Y-%m-%d").date()
        d0 = datetime.strptime(prev["checkin_date"], "%Y-%m-%d").date()
        days_elapsed = max(1, (d1 - d0).days)
        est_spend = max(0.0, float(latest.get("estimated_spending") or 0))
        daily_est_spending = est_spend / days_elapsed
        projected_end_balance = liquid_balance - (daily_est_spending * days_to_payday) - unpaid_fixed

        if operational_fund < 0:
            health_status = "Over Budget"
        elif daily_est_spending <= safe_to_spend:
            health_status = "Sehat"
        elif daily_est_spending <= safe_to_spend * 1.2:
            health_status = "Waspada"
        else:
            health_status = "Boros"
    elif operational_fund < 0:
        health_status = "Over Budget"
    elif is_onboarded:
        health_status = "Sehat (Fase Awal)"

    # 7. Grafik Bulanan: Income, Expense, Saving per Bulan
    monthly_map = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for cf in cashflows:
        ym = str(cf["flow_date"])[:7]
        if cf["flow_type"] == "income":
            monthly_map[ym]["income"] += float(cf["amount"])
        elif cf["flow_type"] == "expense":
            monthly_map[ym]["expense"] += float(cf["amount"])

    for c in checkins:
        ym = str(c["checkin_date"])[:7]
        est = float(c.get("estimated_spending") or 0)
        if est > 0:
            monthly_map[ym]["expense"] += est

    # Tagihan yang sudah dibayar bulan ini
    curr_ym = date.today().strftime("%Y-%m")
    paid_fixed_total = sum(float(f["amount"]) for f in fixed_expenses if f["status"] == "paid")
    if paid_fixed_total > 0:
        monthly_map[curr_ym]["expense"] += paid_fixed_total

    if not monthly_map:
        monthly_map[curr_ym] = {"income": 0.0, "expense": 0.0}

    monthly_summary = []
    for ym in sorted(monthly_map.keys())[-6:]:
        inc = monthly_map[ym]["income"]
        exp = monthly_map[ym]["expense"]
        monthly_summary.append({
            "month": ym,
            "income": inc,
            "expense": exp,
            "saving": inc - exp
        })

    return {
        "is_onboarded": is_onboarded,
        "settings": settings,
        "accounts": accounts,
        "fixed_expenses": fixed_expenses,
        "goals": goals,
        "checkins": checkins,
        "cashflows": cashflows,
        "monthly_summary": monthly_summary,
        "metrics": {
            "total_balance": total_balance,
            "liquid_balance": liquid_balance,
            "invest_balance": invest_balance,
            "receivable_balance": receivable_balance,
            "debt_balance": debt_balance,
            "non_liquid_balance": non_liquid_balance,
            "invest_cost_basis": invest_cost_basis,
            "total_market_gain": total_market_gain,
            "monthly_budget": monthly_budget,
            "used_operational": used_operational,
            "operational_fund": operational_fund,
            "days_to_payday": days_to_payday,
            "safe_to_spend": safe_to_spend,
            "is_initial_mode": is_initial_mode,
            "goal_reserve": goal_reserve,
            "available_for_goals": available_for_goals,
            "unallocated_assets": unallocated_assets,
            "goal_over_allocated": goal_over_allocated,
            "unrec_income": unrec_income,
            "unrec_expense": unrec_expense + unrec_fixed_paid,
            "health_status": health_status,
            "daily_est_spending": daily_est_spending,
            "projected_end_balance": projected_end_balance,
        }
    }

# ================= CRUD & ACTIONS =================
@app.post("/api/sg/settings")
def save_settings(req: SettingsRequest):
    data = req.dict()
    existing = supabase.table("sg_settings").select("cycle_start_date").eq("username", req.username).execute().data
    if not existing or not existing[0].get("cycle_start_date"):
        data["cycle_start_date"] = date.today().isoformat()
    supabase.table("sg_settings").upsert(data).execute()
    return {"status": "success"}

@app.post("/api/sg/accounts")
def add_account(req: AccountRequest):
    data = req.dict()
    if data["cost_basis"] is None or data["cost_basis"] == 0:
        data["cost_basis"] = data["balance"]
    if data["gold_grams"] is None:
        data["gold_grams"] = 0
    supabase.table("sg_accounts").insert(data).execute()
    return {"status": "success"}

@app.delete("/api/sg/accounts/{acc_id}")
def delete_account(acc_id: int):
    supabase.table("sg_accounts").delete().eq("id", acc_id).execute()
    return {"status": "success"}

@app.post("/api/sg/cashflows")
def add_cashflow(req: CashflowRequest):
    data = req.dict()
    if not data["flow_date"]:
        data["flow_date"] = date.today().isoformat()
    # Jika top-up/tarik investasi diarahkan ke rekening tertentu, otomatis update modal awal (cost_basis)
    if req.flow_type == "investment" and req.account_id:
        acc_res = supabase.table("sg_accounts").select("cost_basis, balance").eq("id", req.account_id).execute().data
        if acc_res:
            old_cost = float(acc_res[0].get("cost_basis") if acc_res[0].get("cost_basis") is not None else acc_res[0]["balance"])
            supabase.table("sg_accounts").update({"cost_basis": old_cost + req.amount}).eq("id", req.account_id).execute()
    supabase.table("sg_cashflows").insert(data).execute()
    return {"status": "success"}

@app.delete("/api/sg/cashflows/{cf_id}")
def delete_cashflow(cf_id: int):
    supabase.table("sg_cashflows").delete().eq("id", cf_id).execute()
    return {"status": "success"}

@app.post("/api/sg/fixed-expenses")
def add_fixed_expense(req: FixedExpenseRequest):
    supabase.table("sg_fixed_expenses").insert(req.dict()).execute()
    return {"status": "success"}

@app.patch("/api/sg/fixed-expenses/{exp_id}/toggle")
def toggle_fixed_expense(exp_id: int):
    res = supabase.table("sg_fixed_expenses").select("status").eq("id", exp_id).execute().data
    if not res:
        raise HTTPException(status_code=404, detail="Tagihan tidak ditemukan.")
    new_status = "paid" if res[0]["status"] == "unpaid" else "unpaid"
    update_data = {"status": new_status}
    if new_status == "unpaid":
        update_data["reconciled"] = False
    supabase.table("sg_fixed_expenses").update(update_data).eq("id", exp_id).execute()
    return {"status": "success", "new_status": new_status}

@app.delete("/api/sg/fixed-expenses/{exp_id}")
def delete_fixed_expense(exp_id: int):
    supabase.table("sg_fixed_expenses").delete().eq("id", exp_id).execute()
    return {"status": "success"}

@app.post("/api/sg/goals")
def add_goal(req: GoalRequest):
    data = req.dict()
    if not data["deadline"]:
        data["deadline"] = None
    supabase.table("sg_goals").insert(data).execute()
    return {"status": "success"}

@app.patch("/api/sg/goals/{goal_id}")
def update_goal(goal_id: int, req: GoalUpdateRequest):
    supabase.table("sg_goals").update({"current_amount": req.current_amount}).eq("id", goal_id).execute()
    return {"status": "success"}

@app.delete("/api/sg/goals/{goal_id}")
def delete_goal(goal_id: int):
    supabase.table("sg_goals").delete().eq("id", goal_id).execute()
    return {"status": "success"}

@app.post("/api/sg/checkin")
def submit_checkin(req: CheckinRequest):
    prev_accounts = supabase.table("sg_accounts").select("id, balance, account_type, cost_basis, gold_grams").eq("username", req.username).execute().data
    acc_map = {a["id"]: a for a in prev_accounts}

    prev_liquid = sum(float(a["balance"]) for a in prev_accounts if (a.get("account_type") or "Liquid Cash") == "Liquid Cash")
    prev_invest = sum(float(a["balance"]) for a in prev_accounts if a.get("account_type") in INV_TYPES)

    # Tarik otomatis Arus Kas Besar & Tagihan Paid yang belum direkonsiliasi
    unrec_cfs = supabase.table("sg_cashflows").select("*").eq("username", req.username).eq("is_reconciled", False).execute().data
    unrec_fixed = supabase.table("sg_fixed_expenses").select("*").eq("username", req.username).eq("status", "paid").eq("reconciled", False).execute().data

    auto_income = sum(float(c["amount"]) for c in unrec_cfs if c["flow_type"] == "income")
    auto_expense = sum(float(c["amount"]) for c in unrec_cfs if c["flow_type"] == "expense") + sum(float(f["amount"]) for f in unrec_fixed)
    auto_invest = sum(float(c["amount"]) for c in unrec_cfs if c["flow_type"] == "investment")

    actual_liquid = actual_invest = actual_receivable = actual_debt = 0.0
    manual_inv_transfer = 0.0
    snapshots = []

    for acc in req.accounts:
        old = acc_map.get(acc.id, {})
        acc_type = old.get("account_type") or "Liquid Cash"
        old_cost = float(old.get("cost_basis") if old.get("cost_basis") is not None else old.get("balance", 0))
        old_grams = float(old.get("gold_grams") or 0)

        new_cost = old_cost + acc.topup if acc_type in INV_TYPES else acc.balance
        if acc_type in INV_TYPES:
            manual_inv_transfer += acc.topup

        upd_payload = {
            "balance": acc.balance,
            "cost_basis": new_cost,
            "updated_at": datetime.utcnow().isoformat()
        }
        if acc.gold_grams is not None:
            upd_payload["gold_grams"] = acc.gold_grams
        else:
            upd_payload["gold_grams"] = old_grams

        supabase.table("sg_accounts").update(upd_payload).eq("id", acc.id).execute()

        if acc_type == "Liquid Cash": actual_liquid += acc.balance
        elif acc_type in INV_TYPES: actual_invest += acc.balance
        elif acc_type == "Receivable": actual_receivable += acc.balance
        elif acc_type == "Debt (Utang)": actual_debt += acc.balance

        snapshots.append({"account_name": acc.account_name, "account_type": acc_type, "balance": acc.balance, "cost_basis": new_cost})

    actual_non_liquid = actual_invest + actual_receivable
    actual_net_worth = actual_liquid + actual_non_liquid - actual_debt

    total_income = req.known_income + auto_income
    total_expense = req.known_expenses + auto_expense
    total_inv_transfer = manual_inv_transfer + auto_invest

    # 1. Jalur Belanja Harian (khusus Liquid Cash, tanpa hitung ganda tagihan/arus kas besar)
    expected_liquid = prev_liquid + total_income - total_expense - total_inv_transfer
    estimated_spending = expected_liquid - actual_liquid

    # 2. Jalur Pertumbuhan / Penyusutan Pasar (khusus Invest & Emas)
    expected_invest = prev_invest + total_inv_transfer
    market_gain_loss = actual_invest - expected_invest

    supabase.table("sg_checkins").insert({
        "username": req.username,
        "checkin_date": date.today().isoformat(),
        "total_balance": actual_net_worth,
        "liquid_balance": actual_liquid,
        "non_liquid_balance": actual_non_liquid,
        "expected_balance": expected_liquid,
        "estimated_spending": estimated_spending,
        "investment_transfer": total_inv_transfer,
        "market_gain_loss": market_gain_loss,
        "account_snapshots": snapshots
    }).execute()

    # Tandai arus kas & tagihan paid sudah direkonsiliasi
    if unrec_cfs:
        supabase.table("sg_cashflows").update({"is_reconciled": True}).eq("username", req.username).eq("is_reconciled", False).execute()
    if unrec_fixed:
        supabase.table("sg_fixed_expenses").update({"reconciled": True}).eq("username", req.username).eq("status", "paid").execute()

    return {
        "status": "success",
        "net_worth": actual_net_worth,
        "estimated_spending": estimated_spending,
        "market_gain_loss": market_gain_loss
    }

@app.post("/api/sg/new-cycle/{username}")
def start_new_cycle(username: str):
    supabase.table("sg_fixed_expenses").update({"status": "unpaid", "reconciled": False}).eq("username", username).execute()
    supabase.table("sg_settings").update({
        "cycle_start_date": date.today().isoformat(),
        "cycle_reset_at": datetime.utcnow().isoformat()
    }).eq("username", username).execute()
    return {"status": "success", "message": "Siklus baru dimulai! Budget operasional di-reset & tagihan kembali ke unpaid."}

# ================= ADMIN ROUTES =================
@app.get("/api/admin/users")
def admin_list_users(x_admin_token: Optional[str] = Header(None)):
    verify_admin(x_admin_token)
    users = supabase.table("users").select("username").execute().data
    settings = supabase.table("sg_settings").select("username").execute().data
    accounts = supabase.table("sg_accounts").select("username, balance, account_type").execute().data
    checkins = supabase.table("sg_checkins").select("username").execute().data

    onboarded_set = {s["username"] for s in settings}
    result = []
    for u in users:
        uname = u["username"]
        u_accs = [a for a in accounts if a["username"] == uname]
        u_cis = [c for c in checkins if c["username"] == uname]
        net_worth = sum(-float(a["balance"]) if a.get("account_type") == "Debt (Utang)" else float(a["balance"]) for a in u_accs)
        result.append({
            "username": uname,
            "is_admin": uname == ADMIN_EMAIL,
            "is_onboarded": uname in onboarded_set and len(u_accs) > 0,
            "accounts_count": len(u_accs),
            "total_balance": net_worth,
            "checkins_count": len(u_cis)
        })
    return {"total_users": len(result), "users": result}

@app.delete("/api/admin/users/{target_username}")
def admin_delete_user(target_username: str, x_admin_token: Optional[str] = Header(None)):
    verify_admin(x_admin_token)
    target = target_username.strip().lower()
    if target == ADMIN_EMAIL:
        raise HTTPException(status_code=400, detail="Tidak bisa menghapus akun admin sendiri.")

    for tbl in ["sg_cashflows", "sg_checkins", "sg_goals", "sg_fixed_expenses", "sg_accounts", "sg_settings", "users"]:
        supabase.table(tbl).delete().eq("username", target).execute()

    return {"status": "success", "deleted": target}