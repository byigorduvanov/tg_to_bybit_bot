import threading
import time
import logging

from bybit_trader import open_positions, session, round_step

# Кеш для збереження вже виконаних TP1
executed_tp1 = set()

def monitor_tp_and_move_sl():
    while True:
        for symbol, pos in open_positions.items():
            if symbol in executed_tp1:
                continue  # Пропускаємо, якщо вже оновлювали SL

            try:
                orders = session.get_order_history(
                    category="linear",
                    symbol=symbol,
                    limit=20
                )

                for order in orders.get('result', {}).get('list', []):
                    if order['orderType'] == 'Limit' and order['side'] != pos['side'] and order['qty']:
                        filled_qty = float(order['cumExecQty'])
                        tp_target_qty = round_step(pos['qty'] * 0.25, pos['step'])

                        if abs(filled_qty - tp_target_qty) < 1e-6:
                            logging.info(f"✅ TP1 виконано для {symbol}, переносимо SL у BU...")
                            move_sl_to_breakeven(symbol)
                            executed_tp1.add(symbol)
                            break

            except Exception as e:
                logging.warning(f"⚠️ Помилка при перевірці TP1 по {symbol}: {e}")

        time.sleep(10)


def move_sl_to_breakeven(symbol):
    pos = open_positions[symbol]
    entry_price = pos['entry_price']
    qty = pos['qty']
    side = pos['side']
    position_idx = pos['position_idx']
    close_side = 'Sell' if side == 'Buy' else 'Buy'
    trigger_direction = 2 if close_side == "Sell" else 1  # Buy = 1, Sell = 2

    try:
        session.place_order(
            category="linear",
            symbol=symbol,
            side=close_side,
            order_type="Market",
            qty=qty,
            triggerPrice=entry_price,
            triggerDirection=trigger_direction,
            triggerBy="LastPrice",
            time_in_force="GTC",
            reduce_only=True,
            position_idx=position_idx
        )
        logging.info(f"✅ Стоп-лосс перенесено у BU ({entry_price}) по {symbol}")
    except Exception as e:
        logging.warning(f"⚠️ Не вдалося перенести SL у BU по {symbol}: {e}")




def start_sl_breakeven_monitor():
    thread = threading.Thread(target=monitor_tp_and_move_sl, daemon=True)
    thread.start()
