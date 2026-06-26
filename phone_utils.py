import re
import unicodedata
import sys
from typing import List, Optional

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

VALID_PHONE_PREFIXES = ('02', '03', '04', '05', '07', '08', '09')

VN_DIGITS = {
    'không': '0', 'khong': '0', 'ko': '0', 'khum': '0', 'hông': '0', 'hong': '0', 'k': '0',
    'một': '1', 'mot': '1', 'mốt': '1', 'mụt': '1', 'mut': '1',
    'hai': '2',
    'ba': '3',
    'bốn': '4', 'bon': '4', 'tư': '4', 'tu': '4', 'bun': '4',
    'năm': '5', 'nam': '5', 'nhăm': '5', 'nham': '5', 'lăm': '5', 'lam': '5',
    'sáu': '6', 'sau': '6', 'xáu': '6', 'xau': '6', 'sáo': '6', 'sao': '6', 's6u': '6',
    'bảy': '7', 'bay': '7', 'bẩy': '7',
    'tám': '8', 'tam': '8', 'tém': '8', 'tắm': '8', 'tam': '8',
    'chín': '9', 'chin': '9', 'chính': '9', 'trín': '9', 'trin': '9'
}

DATE_PATTERN = re.compile(r'\b\d{1,2}[/\.-]\d{1,2}[/\.-]\d{4}\b')
EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}')
PHONE_CANDIDATE_PATTERN = re.compile(r'(?<![0-9A-Za-zÀ-ỹ])(?:(?:\+|00)?84|[0oO@35789])(?:[ \t\-\.\/\(\)\[\]]{0,3}[0-9oO@lLiI]){8,12}')
OBFUSCATION_MAP = {
    'o': '0', 'O': '0', '@': '0',
    'l': '1', 'L': '1', 'i': '1', 'I': '1'
}

STANDARD_COUNTS = {
    'một': 1, 'mot': 1, 'mụt': 1, 'mut': 1,
    'hai': 2,
    'ba': 3,
    'bốn': 4, 'bon': 4, 'tư': 4, 'tu': 4, 'bun': 4,
    'năm': 5, 'nam': 5, 'nhăm': 5, 'nham': 5, 'lăm': 5, 'lam': 5,
    'sáu': 6, 'sau': 6, 'xáu': 6, 'xau': 6, 'sáo': 6, 'sao': 6, 's6u': 6,
    'bảy': 7, 'bay': 7, 'bẩy': 7,
    'tám': 8, 'tam': 8, 'tém': 8, 'tắm': 8,
    'chín': 9, 'chin': 9, 'chính': 9, 'trín': 9, 'trin': 9,
    '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9
}

HAN_VIET_COUNTS = {
    'tam': 3, 'tứ': 4, 'tu': 4, 'ngũ': 5, 'ngu': 5,
    'lục': 6, 'luc': 6, 'thất': 7, 'that': 7, 'bát': 8, 'bat': 8, 'cửu': 9, 'cuu': 9
}

COUNT_WORDS = {**STANDARD_COUNTS, **HAN_VIET_COUNTS}

DIGIT_WORDS = {
    'không': '0', 'khong': '0', 'ko': '0', 'khum': '0', 'hông': '0', 'hong': '0', 'k': '0',
    'một': '1', 'mot': '1', 'mốt': '1', 'mụt': '1', 'mut': '1',
    'hai': '2',
    'ba': '3',
    'bốn': '4', 'bon': '4', 'tư': '4', 'tu': '4', 'bun': '4',
    'năm': '5', 'nam': '5', 'nhăm': '5', 'nham': '5', 'lăm': '5', 'lam': '5',
    'sáu': '6', 'sau': '6', 'xáu': '6', 'xau': '6', 'sáo': '6', 'sao': '6', 's6u': '6',
    'bảy': '7', 'bay': '7', 'bẩy': '7',
    'tám': '8', 'tam': '8', 'tém': '8', 'tắm': '8',
    'chín': '9', 'chin': '9', 'chính': '9', 'trín': '9', 'trin': '9',
    '0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9'
}

# Match patterns like: [count] [indicator: số/con/chữ số/c/quý/quy] [digit]
standard_count_pattern = '|'.join(re.escape(k) for k in sorted(STANDARD_COUNTS.keys(), key=len, reverse=True))
han_viet_count_pattern = '|'.join(re.escape(k) for k in sorted(HAN_VIET_COUNTS.keys(), key=len, reverse=True))
indicator_pattern = r'chữ\s+số|chu\s+so|số|so|con|c|quý|quy'
digit_pattern = '|'.join(re.escape(k) for k in sorted(DIGIT_WORDS.keys(), key=len, reverse=True))

REPEATING_PATTERN = re.compile(
    fr'\b({standard_count_pattern})\s+({indicator_pattern})\s+({digit_pattern})\b',
    re.IGNORECASE
)

HAN_VIET_REPEATING_PATTERN = re.compile(
    fr'\b({han_viet_count_pattern})\s*(?:{indicator_pattern})?\s*({digit_pattern})\b',
    re.IGNORECASE
)


def replace_repeating_digits(match):
    count_word = match.group(1).lower()
    digit_word = match.groups()[-1].lower()
    
    count = COUNT_WORDS.get(count_word)
    digit = DIGIT_WORDS.get(digit_word)
    
    if count is not None and digit is not None:
        return digit * count
    return match.group(0)

ENCLOSED_MAP = {
    '\u24ff': '0', # ⓿
    '\u2776': '1', # ❶
    '\u2777': '2', # ❷
    '\u2778': '3', # ❸
    '\u2779': '4', # ❹
    '\u277a': '5', # ❺
    '\u277b': '6', # ❻
    '\u277c': '7', # ❼
    '\u277d': '8', # ❽
    '\u277e': '9', # ❾
    '\u2780': '1', # ➀
    '\u2781': '2', # ➁
    '\u2782': '3', # ➂
    '\u2783': '4', # ➃
    '\u2784': '5', # ➄
    '\u2785': '6', # ➅
    '\u2786': '7', # ➆
    '\u2787': '8', # ➇
    '\u2788': '9', # ➈
    '\u278a': '1', # ➊
    '\u278b': '2', # ➋
    '\u278c': '3', # ➌
    '\u278d': '4', # ➍
    '\u278e': '5', # ➎
    '\u278f': '6', # ➏
    '\u2790': '7', # ➐
    '\u2791': '8', # ➑
    '\u2792': '9', # ➒
    '\U0001f10b': '0', # 🄋
}


def normalize_contact_text(text: str) -> str:
    if not text:
        return ''

    # Strip dates like DD/MM/YYYY
    text = DATE_PATTERN.sub(' ', text)

    # Strip gold karat notations like 18K, 24K, 9K to prevent false phone number detection
    text = re.sub(r'\b(9|10|14|18|24)\s*[kK]\b', r'\1 karat', text)

    # First replace horizontal ellipsis with a single dot before normalization
    text = text.replace('…', '.')

    # Replace common contact/zalo keywords with spaces to prevent them sticking to the digits (e.g. lo092 -> 092)
    text = re.compile(
        r'\b(?:da\s+lo|dalo|zalo|za\s+lo|ze\s+lo|zelo|zlo|da\s+lô|dalo|lo|lô)(?=[0-9oO@lLiI\U0001f000-\U0001ffff\u2460-\u27bf]|\b)',
        re.IGNORECASE
    ).sub(' ', text)

    # Deduplicate any contiguous repeating non-alphanumeric, non-whitespace characters (e.g. ..., //, ,,)
    text = re.compile(r'([^a-zA-Z0-9\s])\1+').sub(r'\1', text)

    text = unicodedata.normalize('NFKC', text)
    text = text.replace('\ufe0f', '').replace('\u20e3', '')
    
    # Map hand emojis and special block/button/other symbol emojis to digits
    text = text.replace('☝', '1')
    text = text.replace('👆', '1')
    text = text.replace('✌', '2')
    text = text.replace('🖐', '5')
    text = text.replace('✋', '5')
    text = text.replace('👌', '0')
    text = text.replace('🅾', '0')
    text = text.replace('🎱', '8')
    text = text.replace('@', '0')
    
    # Translate enclosed negative / circled digits
    text = ''.join(ENCLOSED_MAP.get(c, c) for c in text)

    # Strip common 'no call' phrases to prevent trailing 'ko'/'không' from being decoded as '0'
    text = re.sub(r'(?:không|khong|ko|k)\s+(?:gọi|goi|call)(?:\s+ạ)?', ' ', text, flags=re.IGNORECASE)
    
    # Decode repeating digit pattern (e.g. "bốn số 2" -> "2222")
    text_lower = text.lower()
    text_lower = REPEATING_PATTERN.sub(replace_repeating_digits, text_lower)
    text_lower = HAN_VIET_REPEATING_PATTERN.sub(replace_repeating_digits, text_lower)
    
    # Replace non-alphanumeric and non-whitespace characters with space to prevent splitting phone digits
    text = ''.join(c if (c.isalnum() or c in ' \t\n\r') else ' ' for c in text_lower)

    # Sort keys by length descending to replace longer words first (e.g., 'bay' before 'ba')
    for word in sorted(VN_DIGITS.keys(), key=len, reverse=True):
        text = text.replace(word, VN_DIGITS[word])

    return text




def normalize_phone_candidate(candidate: str) -> Optional[str]:
    if not candidate:
        return None

    mapped = ''.join(OBFUSCATION_MAP.get(ch, ch) for ch in candidate)
    cleaned = re.sub(r'\D', '', mapped)

    if cleaned.startswith('0084'):
        cleaned = '0' + cleaned[4:]
    elif cleaned.startswith('84') and len(cleaned) in (11, 12):
        cleaned = '0' + cleaned[2:]

    # Prepend leading '0' for 9-digit numbers that omit the '0' prefix
    if len(cleaned) == 9 and cleaned.startswith(('3', '5', '7', '8', '9')):
        cleaned = '0' + cleaned

    if len(cleaned) == 10 and cleaned.startswith(VALID_PHONE_PREFIXES):
        return cleaned

    # Handle cases where there is a trailing extraneous digit (like '0' from 'không')
    if len(cleaned) == 11 and cleaned[:10].startswith(VALID_PHONE_PREFIXES):
        return cleaned[:10]

    return None


def extract_phone_candidates(text: str) -> List[str]:
    normalized = normalize_contact_text(text)
    return PHONE_CANDIDATE_PATTERN.findall(normalized)


def extract_phones(text: str, max_results: int = 3) -> List[str]:
    if not text:
        return []

    candidates = extract_phone_candidates(text)
    phones: List[str] = []
    for candidate in candidates:
        normalized = normalize_phone_candidate(candidate)
        if normalized and normalized not in phones:
            phones.append(normalized)
            if len(phones) >= max_results:
                break
    return phones


def extract_email(text: str) -> str:
    if not text:
        return ''

    match = EMAIL_PATTERN.search(text)
    return match.group(0) if match else ''


def extract_contacts(text: str, max_phone_results: int = 3) -> tuple[str, str]:
    phones = extract_phones(text, max_phone_results)
    email = extract_email(text)
    return ','.join(phones), email
