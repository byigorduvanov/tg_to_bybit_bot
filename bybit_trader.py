from shared import session, open_positions, round_step, tp1_order_ids
import math
import logging
import time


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
        'step': step,
        'tp_sl_set': False  # ще не встановлено TP/SL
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
    open_positions[symbol]['tp_sl_set'] = True

    tp_qty = round_step(qty * 0.25, step)
    close_side = 'Sell' if side == 'Buy' else 'Buy'

    logging.info(f"📈 Встановлюємо TP/SL для {symbol}")

    for i, tp in enumerate(tps[:4]):
        try:
            tp_response = session.place_order(
                category="linear",
                symbol=symbol,
                side=close_side,
                order_type="Limit",
                qty=tp_qty,
                price=tp,
                time_in_force="GTC",
                reduce_only=True,
                position_idx=position_idx
            )
            time.sleep(0.2)

            if i == 0:
                tp1_order_id = tp_response.get("result", {}).get("orderId")
                if tp1_order_id:
                    tp1_order_ids[symbol] = tp1_order_id
                    logging.info(f"🧷 Збережено TP1 orderId для {symbol}: {tp1_order_id}")
                else:
                    logging.warning(f"⚠️ Не вдалося отримати orderId для TP1 по {symbol}")

        except Exception as e:
            logging.warning(f"⚠️ Не вдалося виставити TP {tp} по {symbol}: {e}")

    try:
        trigger_dir = 2 if side == 'Buy' else 1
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
