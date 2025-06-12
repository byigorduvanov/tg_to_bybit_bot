from pybit.unified_trading import HTTP
from config import BYBIT_API_KEY, BYBIT_API_SECRET

session = HTTP(api_key=BYBIT_API_KEY, api_secret=BYBIT_API_SECRET)

def place_order(data):
    side = 'Buy' if data['side'] == 'LONG' else 'Sell'
    return session.place_order(
        category='linear',
        symbol=data['symbol'],
        side=side,
        order_type='Limit',
        qty=0.01,  # Налаштуй під свій ризик-менеджмент
        price=data['entry'],
        stop_loss=data['stop'],
        take_profit=data['tp'],
        time_in_force='GoodTillCancel',
    )
