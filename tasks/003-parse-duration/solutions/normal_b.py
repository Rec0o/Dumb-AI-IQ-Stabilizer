import re


def parse_duration(text):
    if not isinstance(text, str):
        raise ValueError(text)
    parts = re.findall(r"(\d+)([hms])", text)
    if not parts or "".join(f"{number}{unit}" for number, unit in parts) != text:
        raise ValueError(text)
    total = 0
    for number, unit in parts:
        total += int(number) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total
