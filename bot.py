import asyncio
import logging
import random
import os

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# Главное меню
def get_main_menu():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Написать сообщение", callback_data="write_msg")],
        [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask_question")],
        [InlineKeyboardButton(text="📬 Мои заявки", callback_data="view_requests")]
    ])
    return keyboard

@dp.message(CommandStart())
async def cmd_start(message: Message):
    text = (
        "Здарова! Это предложка BubLik-a.
"
        "Если у тебя есть вопрос — пиши.
"
        "Если у тебя нет вопроса — тоже пиши.
"
        "Если ты бот — ну прости, у нас тут одни мясные."
    )
    await message.answer(text, reply_markup=get_main_menu())

user_requests = {}

@dp.callback_query(F.data.in_(["write_msg", "ask_question"]))
async def handle_user_action(callback):
    user_id = callback.from_user.id
    action = callback.data
    user_requests[user_id] = {"type": action, "status": "waiting"}
    await bot.send_message(user_id, "Окей, жду твой текст. Не тупи, давай быстрее.")
    await callback.answer()

@dp.message()
async def handle_text(message: Message):
    user_id = message.from_user.id

    if user_id not in user_requests or user_requests[user_id]["status"] != "waiting":
        await message.answer("Используй меню, кожаный. Нажми /start.")
        return

    action = user_requests[user_id]["type"]
    user_requests[user_id]["text"] = message.text
    user_requests[user_id]["status"] = "sent"

    intro = "📝 Новое сообщение" if action == "write_msg" else "❓ Новый вопрос"
    kb = InlineKeyboardBuilder()
    kb.button(text="Ответить", callback_data=f"reply_to_{user_id}")
    await bot.send_message(
        ADMIN_ID,
        f"{intro} от @{message.from_user.username or 'без ника'} ({user_id}):

{message.text}",
        reply_markup=kb.as_markup()
    )

    response = random.choice([
        "✅ Принято. Ответ будет, когда будет.",
        "✅ Принято. Я гляну, если не сдохну от скуки.",
        "✅ Записал. Не спеши ждать, это не доставка еды."
    ])
    await message.answer(response, reply_markup=get_main_menu())

@dp.callback_query(F.data.startswith("reply_to_"))
async def handle_reply_click(callback):
    target_id = int(callback.data.split("_")[-1])
    user_requests[target_id]["status"] = "answered"
    await bot.send_message(ADMIN_ID, f"Пиши ответ для юзера {target_id}:")
    user_requests["current_reply"] = target_id
    await callback.answer("Жду твой ответ…")

@dp.message(F.chat.id == ADMIN_ID)
async def handle_admin_reply(message: Message):
    if "current_reply" not in user_requests:
        return await message.answer("Нет активного запроса на ответ.")

    target_id = user_requests["current_reply"]
    await bot.send_message(target_id, f"📬 Ответ от BubLik:

{message.text}")
    await message.answer("Отправил. Надеюсь, не зря…")
    del user_requests["current_reply"]

@dp.callback_query(F.data == "view_requests")
async def view_requests(callback):
    user_id = callback.from_user.id
    if user_id not in user_requests or "text" not in user_requests[user_id]:
        await callback.answer("Ты ещё ничего не отправлял, бездарь.", show_alert=True)
        return

    req = user_requests[user_id]
    text = req["text"]
    status = req["status"]
    await callback.message.edit_text(
        f"📨 Твоя заявка:

{text}

📌 Статус: {status}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]]
        )
    )
    await callback.answer()

@dp.callback_query(F.data == "back_to_menu")
async def back_to_main(callback):
    await callback.message.edit_text("Чё дальше делать будешь?", reply_markup=get_main_menu())
    await callback.answer()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
