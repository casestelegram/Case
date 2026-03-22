import asyncio
from aiocryptopay import CryptoPay
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import random
import uvicorn

# --- КОНФИГУРАЦИЯ ---
# Твой тестовый токен
API_TOKEN = '553469:AACooXZu9S5crBgynwCd9A17aSSBJx7K228'
# Шансы для кейса 1.0 USDT (лютый дроп)
# Окупаемость всего ~15%.
CASE_CHANCES = [
    {"price": 0.1, "text": "Мусор: Старый нож", "chance": 80},
    {"price": 0.5, "text": "Мусор: Редкий скин", "chance": 15},
    {"price": 2.0, "text": "ОКУП! Х2", "chance": 5} # 5% на окуп
]

crypto = CryptoPay(API_TOKEN, testnet=False) # Поменяй на True, если токен тестовый
app = FastAPI()

# Модели данных
class OpenCaseRequest(BaseModel):
    user_id: str

class DepositRequest(BaseModel):
    user_id: str
    amount: float

# --- БАЗА ДАННЫХ (в памяти, для примера) ---
# В реальном проекте используй SQL или Redis
user_balances = {}

@app.on_event("startup")
async def startup_event():
    # Можно добавить код инициализации
    print("Приложение запущено!")

# --- API ЭНДПОИНТЫ ---

# 1. Получение баланса
@app.get("/api/balance/{user_id}")
async def get_balance(user_id: str):
    balance = user_balances.get(user_id, 0.0)
    return JSONResponse({"balance": balance})

# 2. Пополнение баланса (создание инвойса)
@app.post("/api/deposit")
async def create_deposit(req: DepositRequest):
    # Создаем счет через Crypto Pay
    invoice = await crypto.create_invoice(
        asset='USDT', 
        amount=req.amount,
        description=f"Пополнение баланса (Юзер: {req.user_id})"
    )
    return JSONResponse({"url": invoice.bot_invoice_url, "invoice_id": invoice.invoice_id})

# 3. Открытие кейса (лютый дроп)
@app.post("/api/opencase")
async def open_case(req: OpenCaseRequest):
    user_id = req.user_id
    balance = user_balances.get(user_id, 0.0)

    # Цена кейса
    case_price = 1.0

    if balance < case_price:
        return JSONResponse({"error": "Недостаточно средств!"}, status_code=400)

    # Списываем деньги
    user_balances[user_id] = balance - case_price

    # Рассчитываем дроп
    roll = random.randint(1, 100)
    cumulative_chance = 0
    drop = None

    for item in CASE_CHANCES:
        cumulative_chance += item["chance"]
        if roll <= cumulative_chance:
            drop = item
            break
    
    # Начисляем дроп
    user_balances[user_id] += drop["price"]

    return JSONResponse({
        "balance": user_balances[user_id],
        "drop_text": drop["text"],
        "drop_price": drop["price"]
    })

# --- РАБОТА С WEBAPP ЧАСТЬЮ ---
# Для простоты, мы отдаем index.html напрямую
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
