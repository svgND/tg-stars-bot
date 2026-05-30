# 🌟 Dark Stars Shop Bot

Telegram бот для анонимной покупки Telegram Stars и Premium за криптовалюту.

## Функционал

- ⭐ Покупка Telegram Stars (50, 100, 250, 500, 1000)
- 👑 Покупка Telegram Premium (3, 6, 12 месяцев)
- 👤 Покупка себе или другу по username
- 💳 Оплата через CryptoBot (USDT/TON)
- 🔄 Автоматическая отправка после оплаты через webhook
- 🔒 Полная анонимность — никаких личных данных

## Технологии

- Python 3.14
- Aiogram 3
- CryptoBot API
- Fragment API
- TON Blockchain
- aiohttp (webhook сервер)

## Установка

1. Клонируй репозиторий:
git clone https://github.com/owd/tg-stars-bot

2. Установи зависимости:
pip install aiogram aiohttp python-dotenv fragment-api-lib

3. Заполни `.env` файл:
BOT_TOKEN=твой_токен_от_BotFather
CRYPTO_BOT_TOKEN=твой_токен_от_CryptoBot
TON_SEED=24 слова сид фразы
STEL_SSID=куки с fragment.io
STEL_DT=куки с fragment.io
STEL_TOKEN=куки с fragment.io
STEL_TON_TOKEN=куки с fragment.io

4. Запусти ngrok:
ngrok http 8080

5. Укажи ngrok URL в @CryptoBot как webhook

6. Запусти бота:
python bot.py

## ⚠️ Требования

- Верифицированный аккаунт на fragment.io
- TON кошелёк с балансом
- Аккаунт в @CryptoBot с API ключом

## 📝 Лицензия

MIT


