import re
from typing import Optional


def parse_count_text(value) -> Optional[int]:
    """Normalize count strings like 1,2K / 1.2K / 3M to plain integers."""
    if value is None:
        return None

    raw = str(value).strip()
    if not raw or raw.lower() == "n/a":
        return None

    value_text = raw.lower().replace(",", ".")
    try:
        if "k" in value_text:
            number = re.sub(r"[^0-9.]", "", value_text.replace("k", ""))
            return int(float(number) * 1_000) if number else None
        if "m" in value_text:
            number = re.sub(r"[^0-9.]", "", value_text.replace("m", ""))
            return int(float(number) * 1_000_000) if number else None

        digits = re.sub(r"[^0-9]", "", value_text)
        return int(digits) if digits else None
    except Exception:
        return None


def parse_gmv_vnd(value) -> Optional[int]:
    """Normalize Vietnamese GMV strings to VND integers."""
    if value is None:
        return None

    raw = str(value).strip()
    if not raw or raw.lower() == "n/a":
        return None

    value_text = raw.lower()
    value_text = value_text.replace("₫", "").replace("đ", "").replace("vnđ", "")
    value_text = value_text.replace("+", "").replace(" ", "").replace(",", ".")

    multiplier = 1
    if "tr" in value_text or "triệu" in value_text or "trieu" in value_text:
        multiplier = 1_000_000
        value_text = (
            value_text.replace("triệu", "")
            .replace("trieu", "")
            .replace("tr", "")
        )
    elif "tỷ" in value_text or "ty" in value_text or "b" in value_text or "t" in value_text:
        multiplier = 1_000_000_000
        value_text = (
            value_text.replace("tỷ", "")
            .replace("ty", "")
            .replace("b", "")
            .replace("t", "")
        )
    elif "k" in value_text:
        multiplier = 1_000
        value_text = value_text.replace("k", "")
    elif "m" in value_text:
        multiplier = 1_000_000
        value_text = value_text.replace("m", "")

    number = re.sub(r"[^0-9.]", "", value_text)
    if not number:
        return None

    try:
        return int(round(float(number) * multiplier))
    except Exception:
        return None


def normalize_count_text(value) -> str:
    parsed = parse_count_text(value)
    return "" if parsed is None else str(parsed)


def normalize_gmv_text(value) -> str:
    parsed = parse_gmv_vnd(value)
    return "" if parsed is None else str(parsed)
