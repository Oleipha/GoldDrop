import json
import os
import random
import uuid
from typing import Optional

from aiogram import Bot
from aiogram.utils.web_app import safe_parse_webapp_init_data
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

# ===== НАСТРОЙКИ =====
BOT_TOKEN = ""  # На Render токен подтянется из Environment Variables
USERS_FILE = "users.json"
# =====================

bot = Bot(token=BOT_TOKEN)

# ---------- Кейсы ----------
CASES = {
    "common": {"name": "Обычный кейс", "price": 50, "drops": [
        ("🤍 Белое сердечко", 50, 40), ("🌹 Роза", 100, 25), ("💚 Зелёное сердечко", 150, 15),
        ("🌸 Сакура", 200, 10), ("💙 Синее сердечко", 300, 6), ("🧸 Мишка", 400, 3), ("💎 Алмаз", 800, 1)]},
    "rare": {"name": "Редкий кейс", "price": 150, "drops": [
        ("🌹 Роза", 100, 35), ("💙 Синее сердечко", 300, 25), ("🌸 Сакура", 250, 18),
        ("💜 Фиолетовое сердечко", 500, 12), ("🧸 Мишка", 400, 6), ("💎 Алмаз", 800, 3), ("👑 Корона", 1500, 1)]},
    "epic": {"name": "Эпический кейс", "price": 400, "drops": [
        ("🌸 Сакура", 250, 30), ("💜 Фиолетовое сердечко", 500, 25), ("🧸 Мишка", 400, 20),
        ("💎 Алмаз", 800, 12), ("🦄 Единорог", 1000, 8), ("👑 Корона", 1500, 4), ("🌟 Звезда", 3000, 1)]},
    "legendary": {"name": "Легендарный кейс", "price": 1000, "drops": [
        ("💎 Алмаз", 800, 30), ("🦄 Единорог", 1000, 25), ("👑 Корона", 1500, 20),
        ("🌟 Звезда", 3000, 12), ("🔥 Огненное сердце", 4000, 8), ("🏆 Кубок", 5000, 4), ("🎁 Золотой подарок", 10000, 1)]},
}

# ---------- Апгрейд ----------
# Шансы: mult * success ≈ 90% (10% преимущество системы)
UPGRADE_MULTIPLIERS = {
    "x1.5": {"mult": 1.5, "success": 60},
    "x2":   {"mult": 2.0, "success": 45},
    "x3":   {"mult": 3.0, "success": 30},
    "x5":   {"mult": 5.0, "success": 18},
    "x10":  {"mult": 10.0, "success": 9},
}
UPGRADE_COST = 50

# ---------- Хранилище ----------
def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_users(data):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(user_id: int) -> dict:
    users = load_users()
    uid = str(user_id)
    if uid not in users:
        users[uid] = {"balance": 100, "inventory": []}
        save_users(users)
    if "inventory" not in users[uid]:
        users[uid]["inventory"] = []
    return users[uid]

def save_user(user_id: int, data: dict):
    users = load_users()
    users[str(user_id)] = data
    save_users(users)

# ---------- FastAPI ----------
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def auth(init_data: Optional[str]) -> int:
    if not init_data:
        raise HTTPException(status_code=401, detail="Missing init data")
    try:
        web_app_data = safe_parse_webapp_init_data(token=BOT_TOKEN, init_data=init_data)
        return web_app_data.user.id
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid init data")

class CaseRequest(BaseModel):
    init_data: str
    case_key: str

class UpgradeRequest(BaseModel):
    init_data: str
    item_id: str
    multiplier: str

# ---------- Эндпоинты ----------
@app.get("/")
async def root():
    return FileResponse("index.html")

@app.get("/api/profile")
async def profile(x_telegram_init_data: Optional[str] = Header(None)):
    user_id = auth(x_telegram_init_data)
    user = get_user(user_id)
    return {"user_id": user_id, "balance": user["balance"], "inventory": user["inventory"]}

@app.post("/api/open_case")
async def open_case(req: CaseRequest):
    user_id = auth(req.init_data)
    case = CASES.get(req.case_key)
    if not case:
        raise HTTPException(status_code=400, detail="Unknown case")

    user = get_user(user_id)
    if user["balance"] < case["price"]:
        raise HTTPException(status_code=400, detail="Недостаточно монет")

    user["balance"] -= case["price"]
    drops = case["drops"]
    items = [d[0] for d in drops]
    weights = [d[2] for d in drops]
    result_name = random.choices(items, weights=weights, k=1)[0]
    value = next(d[1] for d in drops if d[0] == result_name)

    new_item = {"id": uuid.uuid4().hex, "name": result_name, "value": value}
    user["inventory"].append(new_item)
    save_user(user_id, user)
    return {"result": result_name, "value": value, "item": new_item, "new_balance": user["balance"]}

@app.post("/api/upgrade")
async def upgrade(req: UpgradeRequest):
    user_id = auth(req.init_data)
    mult_info = UPGRADE_MULTIPLIERS.get(req.multiplier)
    if not mult_info:
        raise HTTPException(status_code=400, detail="Unknown multiplier")

    user = get_user(user_id)
    if user["balance"] < UPGRADE_COST:
        raise HTTPException(status_code=400, detail="Недостаточно монет для апгрейда")

    item = next((i for i in user["inventory"] if i["id"] == req.item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Предмет не найден")

    user["balance"] -= UPGRADE_COST
    user["inventory"] = [i for i in user["inventory"] if i["id"] != req.item_id]

    success_chance = mult_info["success"]
    roll = random.randint(1, 100)
    success = roll <= success_chance

    if success:
        reward_value = int(item["value"] * mult_info["mult"])
        upgraded_item = {"id": uuid.uuid4().hex, "name": item["name"], "value": reward_value}
        user["inventory"].append(upgraded_item)
        message = f"✅ Успех! Предмет улучшен до {reward_value} 💰"
        result_item = upgraded_item
    else:
        message = f"💀 Провал! Предмет сгорел. Шанс был {success_chance}%"
        result_item = None

    save_user(user_id, user)
    return {"success": success, "chance": success_chance, "roll": roll,
            "item": result_item, "new_balance": user["balance"], "message": message}
