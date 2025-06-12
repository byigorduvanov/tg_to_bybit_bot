import requests
from config import NOTIFY_BOT_TOKEN, NOTIFY_CHAT_ID

def notify(text):
    if NOTIFY_BOT_TOKEN and NOTIFY_CHAT_ID:
        url = f"https://api.telegram.org/bot{NOTIFY_BOT_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": NOTIFY_CHAT_ID, "text": text})
