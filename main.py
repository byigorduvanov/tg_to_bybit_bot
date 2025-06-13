import asyncio
import logging
from telethon import TelegramClient, events
from config import API_ID, API_HASH, TELEGRAM_CHANNEL
from signal_parser import parse_signal, parse_tp_sl_message
from bybit_trader import place_order, set_tp_sl_orders, close_position
from tp1_monitor import start_sl_breakeven_monitor

start_sl_breakeven_monitor()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
client = TelegramClient("session", API_ID, API_HASH)

open_signals = {}  # symbol → message_id

CANCEL_KEYWORDS = ["отбой", "не открываем", "не брать сделку"]
CLOSE_KEYWORDS = ["закрыл", "вышел", "закрыта", "сделку закрыта", "прикрыл"]

@client.on(events.NewMessage(chats=TELEGRAM_CHANNEL))
async def handler(event):
    text = event.raw_text.strip().lower()
    msg_id = event.id

    # 🔁 Якщо це відповідь на попередній сигнал
    if event.is_reply:
        reply_msg = await event.get_reply_message()
        if reply_msg:
            original_text = reply_msg.raw_text.strip()
            signal = parse_signal(original_text)
            if signal:
                symbol = signal['symbol']
                if any(kw in text for kw in CANCEL_KEYWORDS):
                    logging.info(f"❌ Отримано відбій для {symbol}, закриваємо або не відкриваємо угоду")
                    try:
                        close_position(symbol)
                        if symbol in open_signals:
                            del open_signals[symbol]
                    except Exception as e:
                        logging.error(f"⚠️ Помилка при скасуванні {symbol}: {e}")
                    return
                elif any(kw in text for kw in CLOSE_KEYWORDS):
                    logging.info(f"🔴 Отримано повідомлення про закриття угоди по {symbol}")
                    try:
                        close_position(symbol)
                        if symbol in open_signals:
                            del open_signals[symbol]
                    except Exception as e:
                        logging.error(f"⚠️ Помилка при закритті {symbol}: {e}")
                    return

    # 📥 Якщо це перший сигнал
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

    # 🛠 Якщо це детальний TP/SL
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
