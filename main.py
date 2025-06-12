import asyncio
import logging
from telethon import TelegramClient, events
from config import API_ID, API_HASH, TELEGRAM_CHANNEL
from signal_parser import parse_signal, parse_tp_sl_message
from bybit_trader import place_order, set_tp_sl_orders
from tp1_monitor import start_sl_breakeven_monitor
start_sl_breakeven_monitor()


# Налаштування логів
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")

client = TelegramClient("session", API_ID, API_HASH)

# Позиції, що очікують TP/SL
open_signals = {}  # symbol → message_id

@client.on(events.NewMessage(chats=TELEGRAM_CHANNEL))
async def handler(event):
    text = event.raw_text.strip()
    msg_id = event.id

    signal = parse_signal(text)
    if signal:
        symbol = signal['symbol']
        logging.info(f"\n📥 НОВЕ ПОВІДОМЛЕННЯ: {text}")
        logging.info(f"🧪 Parsed signal: {signal}")

        try:
            place_order(signal)
            open_signals[symbol] = msg_id
        except Exception as e:
            logging.error(f"❌ Помилка при відкритті позиції: {e}")
        return

    tp_sl = parse_tp_sl_message(text)
    if tp_sl:
        for symbol, sig_msg_id in open_signals.items():
            if msg_id - sig_msg_id <= 10:  # допустимо максимум 10 ID різниці
                logging.info(f"📈 Встановлюємо TP/SL для {symbol}")
                try:
                    set_tp_sl_orders(symbol, sl=tp_sl['sl'], tps=tp_sl['tp'])
                    del open_signals[symbol]
                except Exception as e:
                    logging.error(f"❌ Не вдалося встановити TP/SL для {symbol}: {e}")
                break

async def main():
    await client.start()
    logging.info("🤖 Бот запущений. Очікую повідомлення...")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
