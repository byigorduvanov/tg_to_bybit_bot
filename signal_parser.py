import re

def parse_signal(text):
    match = re.search(r'(\b[A-Z]{2,10})\s*[-–]\s*(LONG|SHORT)', text, re.IGNORECASE)
    if match:
        return {
            'symbol': match.group(1).upper() + "USDT",
            'side': match.group(2).upper()
        }
    return None


def parse_tp_sl_message(text):
    """
    Парсить повідомлення з TP та SL. Повертає словник із стопом і тейками.
    Очікується текст типу:
        Тейк: 0.9230/ 0.9123/ 0.9006/ 0.8868
        Стоп: 0.9612(2.63%)
    """
    result = {}

    # Парсимо тейки
    take_match = re.search(r'Тейк:?\s*([\d\.\/\s]+)', text, re.IGNORECASE)
    if take_match:
        takes_raw = take_match.group(1)
        tps = [float(x.strip()) for x in takes_raw.split('/') if x.strip()]
        if len(tps) == 4:
            result['tp'] = tps

    # Парсимо стоп
    stop_match = re.search(r'Стоп:?\s*(\d+\.?\d*)', text, re.IGNORECASE)
    if stop_match:
        result['sl'] = float(stop_match.group(1))

    return result