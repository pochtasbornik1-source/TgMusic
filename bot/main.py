import logging
import os
import sys
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import WebAppInfo
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from backend.database import supabase

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL")

# Инициализация объектов без их автоматического запуска при импорте
bot = Bot(token=TOKEN) if TOKEN else None
dp = Dispatcher()

@dp.message(CommandStart())
async def command_start_handler(message: types.Message):
    tg_id = message.from_user.id
    full_name = message.from_user.full_name

    try:
        res = supabase.table("users").select("id").eq("telegram_id", tg_id).execute()
        if not res.data:
            supabase.table("users").insert({"telegram_id": tg_id}).execute()
    except Exception as e:
        logging.error(f"Ошибка регистрации в БД: {e}")

    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(
        text="Открыть плеер 🎵",
        web_app=WebAppInfo(url=WEBAPP_URL)
    ))

    await message.answer(
        f"Привет, {full_name}! 👋\n\nДобро пожаловать в TgMusic. Слушай музыку прямо в Telegram!",
        reply_markup=builder.as_markup()
    )