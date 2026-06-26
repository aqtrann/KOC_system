# -*- coding: utf-8 -*-
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 2600, 1700
BG = (248, 250, 252)
TEXT = (17, 24, 39)
MUTED = (75, 85, 99)

OUT = Path.cwd() / "CILOA_System_Scaleup_Mindmap.png"
FONT_REGULAR_PATH = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD_PATH = r"C:\Windows\Fonts\arialbd.ttf"

FONT_TITLE = ImageFont.truetype(FONT_BOLD_PATH, 44)
FONT_NODE = ImageFont.truetype(FONT_BOLD_PATH, 28)
FONT_SUB = ImageFont.truetype(FONT_REGULAR_PATH, 23)
FONT_SMALL = ImageFont.truetype(FONT_REGULAR_PATH, 20)
FONT_CENTER = ImageFont.truetype(FONT_BOLD_PATH, 40)
FONT_CENTER_SUB = ImageFont.truetype(FONT_REGULAR_PATH, 25)


branches = [
    {
        "title": "Supabase DB Chính",
        "items": [
            "leads_global: hồ sơ KOC",
            "campaign_leads: trạng thái theo campaign",
            "message_templates: câu nhắn",
            "outreach_logs + reminders",
        ],
        "pos": (360, 250),
        "color": (219, 234, 254),
        "border": (59, 130, 246),
    },
    {
        "title": "Máy Chính",
        "items": [
            "crawler/enrich duy nhất",
            "worker cho CILOA hiện tại",
            "upload trực tiếp Supabase",
            "backup SQLite mỗi 10 phút",
        ],
        "pos": (2250, 250),
        "color": (220, 252, 231),
        "border": (34, 197, 94),
    },
    {
        "title": "Worker Nhiều Campaign",
        "items": [
            "chạy theo device_id",
            "được gán nhiều campaign",
            "xử lý theo priority",
            "heartbeat báo máy còn sống",
        ],
        "pos": (360, 720),
        "color": (254, 249, 195),
        "border": (234, 179, 8),
    },
    {
        "title": "Campaign = Khách/Job",
        "items": [
            "ngành hàng + keyword group",
            "bộ câu nhắn riêng",
            "sheet reminder riêng",
            "active/pause độc lập",
        ],
        "pos": (2250, 720),
        "color": (255, 237, 213),
        "border": (249, 115, 22),
    },
    {
        "title": "Zalo / Gmail / Reminder",
        "items": [
            "claim lead trước khi gửi",
            "retry failed tối đa 2 lần",
            "reminder 6 tin / 3 ngày",
            "kết quả ghi về Supabase",
        ],
        "pos": (360, 1190),
        "color": (243, 232, 255),
        "border": (168, 85, 247),
    },
    {
        "title": "Phân Quyền Nhân Sự",
        "items": [
            "operators + devices",
            "device_token, không service key",
            "không export/sửa DB",
            "chỉ claim và update kết quả",
        ],
        "pos": (2250, 1190),
        "color": (224, 242, 254),
        "border": (14, 165, 233),
    },
    {
        "title": "An Toàn Dữ Liệu",
        "items": [
            "claim/lock tránh gửi trùng",
            "local_queue khi mất mạng",
            "Supabase thắng SQLite",
            "log từng lần gửi/nhắc",
        ],
        "pos": (980, 1460),
        "color": (255, 228, 230),
        "border": (244, 63, 94),
    },
    {
        "title": "Roadmap Triển Khai",
        "items": [
            "schema -> upload DB cũ",
            "supabase_manager.py",
            "sửa bot theo device_id",
            "test 2 campaign rồi mới nhận job",
        ],
        "pos": (1620, 1460),
        "color": (236, 253, 245),
        "border": (16, 185, 129),
    },
]


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = word if not current else current + " " + word
        if draw.textlength(test, font=font) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_node(draw, cx, cy, title, items, fill, border):
    width, height = 610, 280
    x0, y0 = int(cx - width / 2), int(cy - height / 2)
    box = (x0, y0, x0 + width, y0 + height)
    shadow = (x0 + 8, y0 + 10, x0 + width + 8, y0 + height + 10)
    draw.rounded_rectangle(shadow, radius=26, fill=(226, 232, 240))
    draw.rounded_rectangle(box, radius=26, fill=fill, outline=border, width=5)

    y = y0 + 24
    for line in wrap_text(draw, title, FONT_NODE, width - 60)[:2]:
        draw.text((x0 + 30, y), line, font=FONT_NODE, fill=TEXT)
        y += 34

    y += 4
    draw.line((x0 + 30, y, x0 + width - 30, y), fill=border, width=3)
    y += 16

    for item in items:
        bullet_x = x0 + 36
        bullet_y = y + 10
        draw.ellipse((bullet_x, bullet_y, bullet_x + 9, bullet_y + 9), fill=border)
        for line in wrap_text(draw, item, FONT_SUB, width - 85)[:2]:
            draw.text((x0 + 55, y), line, font=FONT_SUB, fill=TEXT)
            y += 29
        y += 2


def draw_bezier(draw, start, end, color):
    x1, y1 = start
    x2, y2 = end
    ctrl1 = ((x1 + x2) / 2, y1)
    ctrl2 = ((x1 + x2) / 2, y2)
    points = []
    for i in range(42):
        t = i / 41
        x = (
            (1 - t) ** 3 * x1
            + 3 * (1 - t) ** 2 * t * ctrl1[0]
            + 3 * (1 - t) * t**2 * ctrl2[0]
            + t**3 * x2
        )
        y = (
            (1 - t) ** 3 * y1
            + 3 * (1 - t) ** 2 * t * ctrl1[1]
            + 3 * (1 - t) * t**2 * ctrl2[1]
            + t**3 * y2
        )
        points.append((x, y))
    draw.line(points, fill=color, width=6, joint="curve")


def main():
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)

    for x in range(80, W, 80):
        for y in range(80, H, 80):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(226, 232, 240))

    header = "Mindmap Roadmap Scale Up - CILOA System"
    draw.text(((W - draw.textlength(header, font=FONT_TITLE)) / 2, 42), header, font=FONT_TITLE, fill=TEXT)
    subtitle = "Supabase trung tâm | Máy chính crawl & backup | Worker chạy nhiều campaign"
    draw.text(((W - draw.textlength(subtitle, font=FONT_SUB)) / 2, 100), subtitle, font=FONT_SUB, fill=MUTED)

    center_box = (960, 660, 1640, 1020)
    center_cx = (center_box[0] + center_box[2]) // 2
    center_cy = (center_box[1] + center_box[3]) // 2

    for branch in branches:
        draw_bezier(draw, (center_cx, center_cy), branch["pos"], branch["border"])

    shadow = (center_box[0] + 10, center_box[1] + 12, center_box[2] + 10, center_box[3] + 12)
    draw.rounded_rectangle(shadow, radius=36, fill=(203, 213, 225))
    draw.rounded_rectangle(center_box, radius=36, fill=(204, 251, 241), outline=(13, 148, 136), width=6)

    y = center_box[1] + 74
    for line in ["Scale Up", "CILOA System"]:
        draw.text((center_cx - draw.textlength(line, font=FONT_CENTER) / 2, y), line, font=FONT_CENTER, fill=(6, 78, 59))
        y += 52
    y += 14
    for line in ["Từ tool cá nhân", "đến hệ thống nhiều campaign"]:
        draw.text((center_cx - draw.textlength(line, font=FONT_CENTER_SUB) / 2, y), line, font=FONT_CENTER_SUB, fill=(17, 94, 89))
        y += 34

    for branch in branches:
        draw_node(
            draw,
            branch["pos"][0],
            branch["pos"][1],
            branch["title"],
            branch["items"],
            branch["color"],
            branch["border"],
        )

    footer = "Nguyên tắc lõi: leads_global lưu hồ sơ KOC; campaign_leads lưu trạng thái theo từng campaign; worker chạy theo device_id."
    draw.rounded_rectangle((260, H - 95, W - 260, H - 45), radius=18, fill=(241, 245, 249), outline=(203, 213, 225), width=2)
    draw.text(((W - draw.textlength(footer, font=FONT_SMALL)) / 2, H - 80), footer, font=FONT_SMALL, fill=MUTED)

    image.save(OUT, quality=95)
    print(OUT)


if __name__ == "__main__":
    main()
