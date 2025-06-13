# shared.py
from pybit.unified_trading import HTTP
from config import BYBIT_API_KEY, BYBIT_API_SECRET
import math

session = HTTP(api_key=BYBIT_API_KEY, api_secret=BYBIT_API_SECRET)

open_positions = {}  # symbol → position info
tp1_order_ids = {}   # symbol → TP1 orderId


def round_step(value, step):
    return math.floor(value / step) * step
