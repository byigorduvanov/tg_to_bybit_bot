import threading
import time
import logging
from shared import session, open_positions, round_step, tp1_order_ids

executed_tp1 = set()

def monitor_tp_and_move_sl():
    while True:
        for symbol, pos in open_positions.items():
            if symbol in executed_tp1:
                continue
            if not pos.get('tp_sl_set'):
                continue

            tp1_order_id = tp1_order_ids.get(symbol)
            if not tp1_order_id:
                logging.debug(f"⏳ Ордер TP1 для {symbol} ще не збережено")
                continue

            try:
                response = session.get_order_history(
                    category="linear",
                    symbol=symbol,
                    orderId=tp1_order_id
                )
                order_list = response.get("result", {}).get("list", [])
                if not order_list:
                    logging.warning(f"❓ Не знайдено ордера {tp1_order_id} у історії для {symbol}")
                    continue

                order = order_list[0]
                status = order.get("orderStatus")
                cum_exec_qty = float(order.get("cumExecQty", 0.0))
                tp_qty = round_step(pos['qty'] * 0.25, pos['step'])

                logging.info(f"🔍 Перевірка TP1 по {symbol}: статус={status}, виконано={cum_exec_qty}, ціль={tp_qty}")

                if status == "Filled" and abs(cum_exec_qty - tp_qty) < 1e-6:
                    logging.info(f"✅ TP1 (orderId={tp1_order_id}) виконано для {symbol}, переносимо SL у BU...")
                    move_sl_to_breakeven(symbol)
                    executed_tp1.add(symbol)
                else:
                    logging.info(f"⏳ TP1 по {symbol} ще не виконано повністю")

            except Exception as e:
                logging.warning(f"⚠️ Помилка при перевірці TP1 ордера по {symbol}: {e}")

        time.sleep(5)

def move_sl_to_breakeven(symbol):
    pos = open_positions[symbol]
    entry_price = pos['entry_price']
    qty = pos['qty']
    side = pos['side']
    position_idx = pos['position_idx']
    close_side = 'Sell' if side == 'Buy' else 'Buy'
    trigger_direction = 2 if close_side == "Sell" else 1

    try:
        open_orders = session.get_open_orders(category="linear", symbol=symbol)
        for order in open_orders.get("result", {}).get("list", []):
            if (
                order.get("orderType") == "Market"
                and order.get("reduceOnly")
                and float(order.get("qty", 0)) == qty
            ):
                logging.info(f"🗑 Скасовуємо старий SL ордер {order['orderId']} по {symbol}")
                session.cancel_order(category="linear", symbol=symbol, orderId=order["orderId"])
                time.sleep(0.2)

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
