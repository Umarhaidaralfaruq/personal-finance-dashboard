import os
import bcrypt
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client

app = FastAPI()

# Izinkan akses dari GitHub Pages (Frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Nanti bisa dipersempit ke URL GitHub Pages lu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Koneksi Supabase dari Environment Variables Vercel
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ================= MODELS =================
class AuthRequest(BaseModel):
    username: str
    password: str

class AccountRequest(BaseModel):
    username: str
    account_name: str
    account_type: str

class TransactionRequest(BaseModel):
    username: str
    date: str
    type: str # "Income" atau "Expense"
    note: str
    amount: float
    account: str

class AssetRequest(BaseModel):
    username: str
    date: str
    account: str
    balance: float

class GoalRequest(BaseModel):
    username: str
    goal: str
    target: float
    current: float
    unit: str # "Rp" atau "Gram"

# ================= ROUTES: AUTH =================
@app.get("/")
def health_check():
    return {"status": "Finance.Hub API is running"}

@app.post("/api/login")
def login(req: AuthRequest):
    usr = req.username.strip().lower()
    res = supabase.table("users").select("password").eq("username", usr).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Username tidak ditemukan.")
    
    stored_hash = res.data[0]["password"].encode("utf-8")
    if bcrypt.checkpw(req.password.encode("utf-8"), stored_hash):
        return {"status": "success", "username": usr}
    raise HTTPException(status_code=401, detail="Password salah!")

@app.post("/api/register")
def register(req: AuthRequest):
    usr = req.username.strip().lower()
    check = supabase.table("users").select("username").eq("username", usr).execute()
    if check.data:
        raise HTTPException(status_code=400, detail="Username sudah terpakai.")
    
    hashed = bcrypt.hashpw(req.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    supabase.table("users").insert({"username": usr, "password": hashed}).execute()
    return {"status": "success", "message": "Akun berhasil dibuat!"}

# ================= ROUTES: DASHBOARD DATA =================
@app.get("/api/data/{username}")
def get_all_data(username: str):
    """Mengambil seluruh data user dalam 1 kali request agar frontend cepat."""
    tx = supabase.table("transactions").select("*").eq("username", username).execute().data
    assets = supabase.table("assets").select("*").eq("username", username).execute().data
    goals = supabase.table("goals").select("*").eq("username", username).execute().data
    accounts = supabase.table("accounts").select("*").eq("username", username).execute().data
    
    return {
        "accounts": accounts,
        "transactions": tx,
        "assets": assets,
        "goals": goals
    }

# ================= ROUTES: CRUD =================
@app.post("/api/accounts")
def add_account(req: AccountRequest):
    supabase.table("accounts").insert(req.dict()).execute()
    return {"status": "success"}

@app.post("/api/transactions")
def add_transaction(req: TransactionRequest):
    supabase.table("transactions").insert(req.dict()).execute()
    return {"status": "success"}

@app.delete("/api/transactions/{tx_id}")
def delete_transaction(tx_id: int):
    supabase.table("transactions").delete().eq("id", tx_id).execute()
    return {"status": "success"}

@app.post("/api/assets")
def add_asset(req: AssetRequest):
    # Cek apakah akun ini baru pertama kali diinput saldonya (fitur sistem pintar dari App.py)
    existing = supabase.table("assets").select("id").eq("username", req.username).eq("account", req.account).execute().data
    is_new_account = len(existing) == 0

    supabase.table("assets").insert(req.dict()).execute()

    if is_new_account and req.balance > 0:
        supabase.table("transactions").insert({
            "username": req.username,
            "date": req.date,
            "type": "Income",
            "note": "Saldo Awal",
            "amount": req.balance,
            "account": req.account
        }).execute()
        return {"status": "success", "auto_synced": True}
    return {"status": "success", "auto_synced": False}

@app.delete("/api/assets/{asset_id}")
def delete_asset(asset_id: int):
    supabase.table("assets").delete().eq("id", asset_id).execute()
    return {"status": "success"}

@app.post("/api/goals")
def add_or_update_goal(req: GoalRequest):
    supabase.table("goals").insert(req.dict()).execute()
    return {"status": "success"}

@app.delete("/api/goals/{username}/{goal_name}")
def delete_goal(username: str, goal_name: str):
    supabase.table("goals").delete().eq("username", username).eq("goal", goal_name).execute()
    return {"status": "success"}