import re

def parse_signal(text):
    match = re.search(r'(LONG|SHORT)\s*\$?(\w+)[\s\S]*?ENTRY:?\s*(\d+)[\s\S]*?STOP:?\s*(\d+)[\s\S]*?TP:?\s*(\d+)', text, re.IGNORECASE)
    if match:
        return {
            'side': match.group(1).upper(),
            'symbol': match.group(2).upper(),
            'entry': float(match.group(3)),
            'stop': float(match.group(4)),
            'tp': float(match.group(5)),
        }
    return None
