import logging
from telethon import TelegramClient, events
from config import API_ID, API_HASH, TELEGRAM_CHANNEL
from signal_parser import parse_signal
from bybit_trader import place_order
from notifier import notify

logging.basicConfig(filename='logs/bot.log', level=logging.INFO)

client = TelegramClient('session', API_ID, API_HASH)

@client.on(events.NewMessage(chats=TELEGRAM_CHANNEL))
async def handler(event):
    text = event.message.message
    signal = parse_signal(text)
    if signal:
        logging.info(f"Parsed signal: {signal}")
        try:
            response = place_order(signal)
            notify(f"✅ Order placed: {signal['symbol']} {signal['side']}")
            logging.info(f"Order response: {response}")
        except Exception as e:
            notify(f"❌ Error placing order: {str(e)}")
            logging.error(f"Order error: {e}")

client.start()
client.run_until_disconnected()
