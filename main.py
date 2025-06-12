import logging
from telethon import TelegramClient, events
from config import API_ID, API_HASH, TELEGRAM_CHANNEL
from signal_parser import parse_signal
from bybit_trader import place_order, get_balance
from notifier import notify
import datetime

# Логи в консоль + файл
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/messages.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

client = TelegramClient("session", API_ID, API_HASH)

# Виводимо баланс при запуску
try:
    balance = get_balance()
    logging.info(f"💰 Баланс USDT: {balance:.2f}")
except Exception as e:
    logging.error(f"❌ Помилка при отриманні балансу: {e}")

@client.on(events.NewMessage)
async def handler(event):
    if event.chat_id != TELEGRAM_CHANNEL:
        return

    text = event.message.message
    logging.info(f"\n📥 НОВЕ ПОВІДОМЛЕННЯ: {text}")

    signal = parse_signal(text)
    logging.info(f"🧪 Parsed signal: {signal}")

    if signal:
        try:
            response = place_order(signal)
            notify(f"✅ Ордер відкрито: {signal['symbol']} {signal['side']}")
            logging.info(f"📦 Відповідь від Bybit: {response}")
        except Exception as e:
            notify(f"❌ Помилка при відкритті ордера: {e}")
            logging.error(f"❌ Помилка: {e}")

client.start()
logging.info("🤖 Бот запущений. Очікую повідомлення...")
client.run_until_disconnected()
