import re

def parse_signal(text):
    match = re.search(r'(\b[A-Z]{2,10})\s*[-–]\s*(LONG|SHORT)', text, re.IGNORECASE)
    if match:
        return {
            'symbol': match.group(1).upper() + "USDT",
            'side': match.group(2).upper()
        }
    return None
