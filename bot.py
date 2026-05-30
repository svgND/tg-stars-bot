import asyncio
import logging
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiohttp import web
from fragment_api_lib.client import FragmentAPIClient

BOT_TOKEN = "YOUR_BOT_TOKEN"
CRYPTO_BOT_TOKEN = "YOUR_CRYPTO_BOT_TOKEN"
SUPPORT_USERNAME = "YOUR_SUPPORT_USERNAME"
WEBHOOK_PATH = "/"
PORT = 8080

TON_SEED = "word1 word2 word3 ... word24"
FRAGMENT_COOKIES = "stel_ssid=...; stel_dt=...; stel_token=...; stel_ton_token=..."
STAR_PACKAGES = {
    "50":   {"stars": 50,   "price": 65},
    "100":  {"stars": 100,  "price": 120},
    "250":  {"stars": 250,  "price": 280},
    "500":  {"stars": 500,  "price": 540},
    "1000": {"stars": 1000, "price": 1000},
}

PREMIUM_PACKAGES = {
    "3":  {"months": 3,  "price": 1050},
    "6":  {"months": 6,  "price": 1350},
    "12": {"months": 12, "price": 2390},
}

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
fragment = FragmentAPIClient()

class OrderState(StatesGroup):
    waiting_for_username = State()

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Купить звёзды", callback_data="buy_stars")],
        [InlineKeyboardButton(text="👑 Купить Premium", callback_data="buy_premium")],
        [InlineKeyboardButton(text="💬 Поддержка", url=f"https://t.me/{SUPPORT_USERNAME}")],
    ])

def stars_menu():
    buttons = []
    for key, pkg in STAR_PACKAGES.items():
        buttons.append([InlineKeyboardButton(
            text=f"⭐ {pkg['stars']} звёзд — {pkg['price']}₽",
            callback_data=f"stars_{key}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def premium_menu():
    buttons = []
    for key, pkg in PREMIUM_PACKAGES.items():
        buttons.append([InlineKeyboardButton(
            text=f"👑 {pkg['months']} мес. — {pkg['price']}₽",
            callback_data=f"premium_{key}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def recipient_menu(key, prefix="stars"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Себе", callback_data=f"self_{prefix}_{key}")],
        [InlineKeyboardButton(text="👥 Другу", callback_data=f"friend_{prefix}_{key}")],
        [InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="buy_stars" if prefix == "stars" else "buy_premium"
        )],
    ])

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Добро пожаловать в <b>Dark Stars Shop</b>!\n\n"
        "⭐ Покупай Telegram Stars и Premium анонимно за крипту.\n"
        "🔒 Никаких данных — только USDT/TON.\n\n"
        "Выбери действие:",
        reply_markup=main_menu(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "back")
async def back(callback: CallbackQuery):
    await callback.message.edit_text(
        "👋 Добро пожаловать в <b>Dark Stars Shop</b>!\n\n"
        "⭐ Покупай Telegram Stars и Premium анонимно за крипту.\n"
        "🔒 Никаких данных — только USDT/TON.\n\n"
        "Выбери действие:",
        reply_markup=main_menu(),
        parse_mode="HTML"
    )

# ===== ЗВЁЗДЫ =====

@dp.callback_query(F.data == "buy_stars")
async def buy_stars(callback: CallbackQuery):
    await callback.message.edit_text(
        "⭐ <b>Выбери пакет звёзд:</b>\n\n"
        "Оплата принимается в USDT/TON через CryptoBot.",
        reply_markup=stars_menu(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("stars_"))
async def stars_selected(callback: CallbackQuery):
    key = callback.data.split("_")[1]
    pkg = STAR_PACKAGES[key]
    await callback.message.edit_text(
        f"⭐ <b>{pkg['stars']} звёзд — {pkg['price']}₽</b>\n\n"
        f"Кому отправить звёзды?",
        reply_markup=recipient_menu(key, "stars"),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("self_stars_"))
async def stars_for_self(callback: CallbackQuery):
    key = callback.data.split("_")[2]
    pkg = STAR_PACKAGES[key]
    username = callback.from_user.username
    if not username:
        await callback.answer("У тебя нет username в Telegram!", show_alert=True)
        return
    await show_stars_invoice(callback, key, pkg, username)

@dp.callback_query(F.data.startswith("friend_stars_"))
async def stars_for_friend(callback: CallbackQuery, state: FSMContext):
    key = callback.data.split("_")[2]
    await state.update_data(key=key, order_type="stars")
    await state.set_state(OrderState.waiting_for_username)
    await callback.message.edit_text(
        "👥 <b>Введи username друга:</b>\n\n"
        "Например: <code>@username</code> или просто <code>username</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"stars_{key}")]
        ]),
        parse_mode="HTML"
    )

async def show_stars_invoice(callback, key, pkg, username):
    await callback.message.edit_text(
        f"⭐ <b>{pkg['stars']} звёзд</b>\n"
        f"👤 Получатель: <b>@{username}</b>\n"
        f"💵 Цена: <b>{pkg['price']}₽</b>\n\n"
        f"Нажми кнопку ниже чтобы создать счёт:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Создать счёт", callback_data=f"pay_stars_{key}_{username}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="buy_stars")],
        ]),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("pay_stars_"))
async def pay_stars(callback: CallbackQuery):
    parts = callback.data.split("_")
    key = parts[2]
    username = parts[3]
    pkg = STAR_PACKAGES[key]
    await callback.answer("Создаю счёт...")
    usdt_amount = round(pkg["price"] / 77, 2)
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://pay.crypt.bot/api/createInvoice",
            headers={"Crypto-Pay-API-Token": CRYPTO_BOT_TOKEN},
            json={
                "asset": "USDT",
                "amount": str(usdt_amount),
                "description": f"⭐ {pkg['stars']} Telegram Stars → @{username}",
                "payload": f"stars:{callback.from_user.id}:{username}:{key}",
                "expires_in": 3600
            }
        ) as resp:
            data = await resp.json()
    if data.get("ok"):
        pay_url = data["result"]["bot_invoice_url"]
        await callback.message.edit_text(
            f"💳 <b>Счёт создан!</b>\n\n"
            f"⭐ {pkg['stars']} звёзд → <b>@{username}</b>\n"
            f"💵 Сумма: <b>{pkg['price']}₽ (~${usdt_amount} USDT)</b>\n\n"
            f"⏱ Счёт действителен 1 час.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Оплатить", url=pay_url)],
                [InlineKeyboardButton(text="◀️ Назад", callback_data="buy_stars")],
            ]),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text("❌ Ошибка создания счёта. Попробуй позже.")

# ===== ПРЕМИУМ =====

@dp.callback_query(F.data == "buy_premium")
async def buy_premium(callback: CallbackQuery):
    await callback.message.edit_text(
        "👑 <b>Выбери срок Telegram Premium:</b>\n\n"
        "Оплата принимается в USDT/TON через CryptoBot.",
        reply_markup=premium_menu(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("premium_"))
async def premium_selected(callback: CallbackQuery):
    key = callback.data.split("_")[1]
    pkg = PREMIUM_PACKAGES[key]
    await callback.message.edit_text(
        f"👑 <b>Telegram Premium {pkg['months']} мес. — {pkg['price']}₽</b>\n\n"
        f"Кому отправить Premium?",
        reply_markup=recipient_menu(key, "premium"),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("self_premium_"))
async def premium_for_self(callback: CallbackQuery):
    key = callback.data.split("_")[2]
    pkg = PREMIUM_PACKAGES[key]
    username = callback.from_user.username
    if not username:
        await callback.answer("У тебя нет username в Telegram!", show_alert=True)
        return
    await show_premium_invoice(callback, key, pkg, username)

@dp.callback_query(F.data.startswith("friend_premium_"))
async def premium_for_friend(callback: CallbackQuery, state: FSMContext):
    key = callback.data.split("_")[2]
    await state.update_data(key=key, order_type="premium")
    await state.set_state(OrderState.waiting_for_username)
    await callback.message.edit_text(
        "👥 <b>Введи username друга:</b>\n\n"
        "Например: <code>@username</code> или просто <code>username</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"premium_{key}")]
        ]),
        parse_mode="HTML"
    )

async def show_premium_invoice(callback, key, pkg, username):
    usdt_amount = round(pkg["price"] / 77, 2)
    await callback.message.edit_text(
        f"👑 <b>Telegram Premium {pkg['months']} мес.</b>\n"
        f"👤 Получатель: <b>@{username}</b>\n"
        f"💵 Цена: <b>{pkg['price']}₽ (~${usdt_amount} USDT)</b>\n\n"
        f"Нажми кнопку ниже чтобы создать счёт:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Создать счёт", callback_data=f"pay_prem_{key}_{username}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="buy_premium")],
        ]),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("pay_prem_"))
async def pay_premium(callback: CallbackQuery):
    parts = callback.data.split("_")
    key = parts[2]
    username = parts[3]
    pkg = PREMIUM_PACKAGES[key]
    await callback.answer("Создаю счёт...")
    usdt_amount = round(pkg["price"] / 77, 2)
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://pay.crypt.bot/api/createInvoice",
            headers={"Crypto-Pay-API-Token": CRYPTO_BOT_TOKEN},
            json={
                "asset": "USDT",
                "amount": str(usdt_amount),
                "description": f"👑 Telegram Premium {pkg['months']} мес. → @{username}",
                "payload": f"prem:{callback.from_user.id}:{username}:{key}",
                "expires_in": 3600
            }
        ) as resp:
            data = await resp.json()
    if data.get("ok"):
        pay_url = data["result"]["bot_invoice_url"]
        await callback.message.edit_text(
            f"💳 <b>Счёт создан!</b>\n\n"
            f"👑 Premium {pkg['months']} мес. → <b>@{username}</b>\n"
            f"💵 Сумма: <b>{pkg['price']}₽ (~${usdt_amount} USDT)</b>\n\n"
            f"⏱ Счёт действителен 1 час.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Оплатить", url=pay_url)],
                [InlineKeyboardButton(text="◀️ Назад", callback_data="buy_premium")],
            ]),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text("❌ Ошибка создания счёта. Попробуй позже.")

# ===== ВВОД USERNAME =====

@dp.message(OrderState.waiting_for_username)
async def process_username(message: Message, state: FSMContext):
    data = await state.get_data()
    key = data["key"]
    order_type = data.get("order_type", "stars")
    username = message.text.replace("@", "").strip()
    await state.clear()

    if order_type == "premium":
        pkg = PREMIUM_PACKAGES[key]
        usdt_amount = round(pkg["price"] / 77, 2)
        await message.answer(
            f"👑 <b>Telegram Premium {pkg['months']} мес.</b>\n"
            f"👥 Получатель: <b>@{username}</b>\n"
            f"💵 Цена: <b>{pkg['price']}₽ (~${usdt_amount} USDT)</b>\n\n"
            f"Нажми кнопку ниже чтобы создать счёт:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Создать счёт", callback_data=f"pay_prem_{key}_{username}")],
                [InlineKeyboardButton(text="◀️ Назад", callback_data="buy_premium")],
            ]),
            parse_mode="HTML"
        )
    else:
        pkg = STAR_PACKAGES[key]
        await message.answer(
            f"⭐ <b>{pkg['stars']} звёзд</b>\n"
            f"👥 Получатель: <b>@{username}</b>\n"
            f"💵 Цена: <b>{pkg['price']}₽</b>\n\n"
            f"Нажми кнопку ниже чтобы создать счёт:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Создать счёт", callback_data=f"pay_stars_{key}_{username}")],
                [InlineKeyboardButton(text="◀️ Назад", callback_data="buy_stars")],
            ]),
            parse_mode="HTML"
        )

# ===== WEBHOOK =====

async def handle_webhook(request):
    data = await request.json()
    logging.info(f"Webhook received: {data}")

    if data.get("update_type") == "invoice_paid":
        invoice = data["payload"]
        payload = invoice.get("payload", "")

        if payload.startswith("stars:"):
            parts = payload.split(":")
            user_id, username, key = parts[1], parts[2], parts[3]
            pkg = STAR_PACKAGES.get(key)
            if pkg:
                await bot.send_message(
                    int(user_id),
                    f"⏳ <b>Оплата получена!</b>\n\nОтправляю {pkg['stars']} звёзд на @{username}...",
                    parse_mode="HTML"
                )
                result = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: fragment.buy_stars(
                        username=username,
                        amount=pkg["stars"],
                        seed=TON_SEED,
                        fragment_cookies=FRAGMENT_COOKIES
                    )
                )
                if result:
                    await bot.send_message(
                        int(user_id),
                        f"✅ <b>Готово!</b>\n\n⭐ {pkg['stars']} звёзд отправлены на @{username}!\nСпасибо за покупку! 🎉",
                        parse_mode="HTML"
                    )
                else:
                    await bot.send_message(
                        int(user_id),
                        f"❌ Ошибка отправки. Свяжись с поддержкой: @{SUPPORT_USERNAME}",
                        parse_mode="HTML"
                    )

        elif payload.startswith("prem:"):
            parts = payload.split(":")
            user_id, username, key = parts[1], parts[2], parts[3]
            pkg = PREMIUM_PACKAGES.get(key)
            if pkg:
                await bot.send_message(
                    int(user_id),
                    f"⏳ <b>Оплата получена!</b>\n\nОтправляю Premium {pkg['months']} мес. на @{username}...",
                    parse_mode="HTML"
                )
                result = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: fragment.buy_premium(
                        username=username,
                        duration=pkg["months"],
                        seed=TON_SEED,
                        fragment_cookies=FRAGMENT_COOKIES
                    )
                )
                if result:
                    await bot.send_message(
                        int(user_id),
                        f"✅ <b>Готово!</b>\n\n👑 Premium {pkg['months']} мес. отправлен на @{username}!\nСпасибо за покупку! 🎉",
                        parse_mode="HTML"
                    )
                else:
                    await bot.send_message(
                        int(user_id),
                        f"❌ Ошибка отправки. Свяжись с поддержкой: @{SUPPORT_USERNAME}",
                        parse_mode="HTML"
                    )

    return web.Response(text="ok")

async def main():
    logging.basicConfig(level=logging.INFO)
    app = web.Application()
    app.router.add_post(WEBHOOK_PATH, handle_webhook)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logging.info(f"Webhook server started on port {PORT}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())