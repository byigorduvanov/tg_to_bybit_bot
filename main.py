import asyncio
import logging
from telethon import TelegramClient, events
from config import API_ID, API_HASH, TELEGRAM_CHANNEL
from signal_parser import parse_signal, parse_tp_sl_message
from bybit_trader import place_order, set_tp_sl_orders, close_position, partial_close_and_move_sl
from tp1_monitor import start_sl_breakeven_monitor

start_sl_breakeven_monitor()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
client = TelegramClient("session", API_ID, API_HASH)

# symbol → {'entry_id': int, 'tp_sl_id': Optional[int]}
open_signals = {}

CANCEL_KEYWORDS = ["отбой", "не открываем", "не брать сделку"]
CLOSE_KEYWORDS = ["закрыл", "вышел", "закрыта", "сделку закрыта"]
PARTIAL_FIX_KEYWORDS = ["фиксируем сейчас 25"]


@client.on(events.NewMessage(chats=TELEGRAM_CHANNEL))
async def handler(event):
    text = event.raw_text.strip().lower()
    msg_id = event.id

    # 🔁 Обробка відповіді на попереднє повідомлення
    if event.is_reply:
        reply_msg = await event.get_reply_message()
        if reply_msg:
            original_text = reply_msg.raw_text.strip()

            signal = parse_signal(original_text)
            tp_sl = parse_tp_sl_message(original_text)

            for symbol, ids in list(open_signals.items()):
                is_entry_reply = signal and signal['symbol'] == symbol and ids.get('entry_id') == reply_msg.id
                is_tp_sl_reply = tp_sl and ids.get('tp_sl_id') == reply_msg.id

                if is_entry_reply or is_tp_sl_reply:
                    if any(kw in text for kw in CANCEL_KEYWORDS):
                        logging.info(f"❌ Отримано відбій для {symbol} (entry або tp/sl), скасовуємо")
                        close_position(symbol)
                        open_signals.pop(symbol, None)
                        return
                    elif any(kw in text for kw in CLOSE_KEYWORDS):
                        logging.info(f"🔴 Отримано закриття угоди по {symbol} (entry або tp/sl)")
                        close_position(symbol)
                        open_signals.pop(symbol, None)
                        return
                    elif any(kw in text for kw in PARTIAL_FIX_KEYWORDS):
                        logging.info(f"🟡 Отримано фіксацію 25% і перенесення SL у BU по {symbol}")
                        try:
                            partial_close_and_move_sl(symbol)
                        except Exception as e:
                            logging.warning(f"⚠️ Не вдалося частково закрити та перенести SL по {symbol}: {e}")
                        return

    # 📥 Новий сигнал
    signal = parse_signal(text)
    if signal:
        symbol = signal['symbol']
        logging.info(f"\n📥 НОВЕ ПОВІДОМЛЕННЯ: {text}")
        logging.info(f"🧪 Parsed signal: {signal}")

        try:
            place_order(signal)
            open_signals[symbol] = {'entry_id': msg_id, 'tp_sl_id': None}
        except Exception as e:
            logging.error(f"❌ Помилка при відкритті позиції: {e}")
        return

    # 🛠 TP/SL
    tp_sl = parse_tp_sl_message(text)
    if tp_sl:
        for symbol, ids in open_signals.items():
            if ids['tp_sl_id'] is None and msg_id - ids['entry_id'] <= 10:
                logging.info(f"📈 Встановлюємо TP/SL для {symbol}")
                try:
                    set_tp_sl_orders(symbol, sl=tp_sl['sl'], tps=tp_sl['tp'])
                    open_signals[symbol]['tp_sl_id'] = msg_id
                except Exception as e:
                    logging.error(f"❌ Не вдалося встановити TP/SL для {symbol}: {e}")
                break


async def main():
    await client.start()
    logging.info("🤖 Бот запущений. Очікую повідомлення...")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
