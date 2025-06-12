from pybit.unified_trading import HTTP
from config import BYBIT_API_KEY, BYBIT_API_SECRET
import math
import logging
import time

session = HTTP(api_key=BYBIT_API_KEY, api_secret=BYBIT_API_SECRET)

open_positions = {}  # symbol -> {'qty': ..., 'side': ..., 'entry_price': ..., 'position_idx': ..., 'step': ...}


def round_step(value, step):
    return math.floor(value / step) * step


def get_balance():
    wallet = session.get_wallet_balance(accountType="UNIFIED", coin="USDT")
    return float(wallet['result']['list'][0]['coin'][0]['walletBalance'])


def place_order(data, leverage=10):
    symbol = data['symbol']
    side = 'Buy' if data['side'] == 'LONG' else 'Sell'
    position_idx = 1 if side == 'Buy' else 2

    ticker = session.get_tickers(category="linear", symbol=symbol)
    price = float(ticker['result']['list'][0]['lastPrice'])

    info = session.get_instruments_info(category="linear", symbol=symbol)
    lot_info = info['result']['list'][0]['lotSizeFilter']
    step = float(lot_info['qtyStep'])
    min_qty = float(lot_info['minOrderQty'])
    min_value = float(lot_info.get('minNotionalValue', 5))

    balance = get_balance()
    raw_qty = balance / price
    qty = round_step(raw_qty, step)

    logging.info(f"💡 Balance: {balance}, Price: {price}, Qty: {qty}, Step: {step}")

    if qty < min_qty or qty * price < min_value:
        raise ValueError(f"❌ Qty {qty} * price {price} = {qty * price} < мінімального {min_value} USDT")

    try:
        session.set_leverage(
            category="linear",
            symbol=symbol,
            buyLeverage=leverage,
            sellLeverage=leverage,
            position_idx=position_idx
        )
    except Exception as e:
        logging.warning(f"⚠️ Не вдалося встановити плече для {symbol}: {e}")

    try:
        response = session.place_order(
            category="linear",
            symbol=symbol,
            side=side,
            order_type="Market",
            qty=qty,
            time_in_force="GoodTillCancel",
            reduce_only=False,
            position_idx=position_idx
        )
    except Exception as e:
        raise ValueError(f"❌ Помилка при відкритті позиції: {e}")

    open_positions[symbol] = {
        'qty': qty,
        'side': side,
        'entry_price': price,
        'position_idx': position_idx,
        'step': step
    }

    return response


def set_tp_sl_orders(symbol, sl, tps):
    if symbol not in open_positions:
        raise ValueError(f"🚫 Позиція по {symbol} не знайдена")

    pos = open_positions[symbol]
    qty = pos['qty']
    side = pos['side']
    position_idx = pos['position_idx']
    step = pos['step']

    tp_qty = round_step(qty * 0.25, step)
    close_side = 'Sell' if side == 'Buy' else 'Buy'

    logging.info(f"📈 Встановлюємо TP/SL для {symbol}")

    # --- Тейк-профіти (Limit ордери) ---
    for tp in tps[:4]:
        try:
            session.place_order(
                category="linear",
                symbol=symbol,
                side=close_side,
                order_type="Limit",
                qty=tp_qty,
                price=tp,
                time_in_force="GTC",  # FIXED here
                reduce_only=True,
                position_idx=position_idx
            )
            time.sleep(0.2)
        except Exception as e:
            logging.warning(f"⚠️ Не вдалося виставити TP {tp} по {symbol}: {e}")

    # --- Стоп-лосс (Trigger Stop-Market) ---
    try:
        trigger_dir = 2 if side == 'Buy' else 1  # Buy → trigger if price ↓, Sell → trigger if price ↑
        session.place_order(
            category="linear",
            symbol=symbol,
            side=close_side,
            order_type="Market",
            qty=qty,
            triggerPrice=sl,
            triggerDirection=trigger_dir,
            triggerBy="LastPrice",
            time_in_force="GTC",
            reduce_only=True,
            position_idx=position_idx
        )
    except Exception as e:
        logging.warning(f"⚠️ Не вдалося виставити SL по {symbol}: {e}")

