import smtplib
import time
import sys
import random
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import config
import db_manager

SENDER_EMAIL = config.GMAIL_USER
PASSWORD = config.GMAIL_APP_PASSWORD


def safe_print_string(text: str) -> str:
    if not text:
        return ""
    import unicodedata
    normalized = unicodedata.normalize('NFKD', str(text))
    return normalized.encode('ascii', 'ignore').decode('ascii')


def send_email(receiver_email, name):
    project = getattr(config, "ACTIVE_PROJECT", "ciloa")
    if project == "bot_giat":
        subject = "[HARBJOEN] Lời mời hợp tác Review / Livestream sản phẩm"
    else:
        subject = "[CILOA Watch] Lời mời hợp tác Review / Livestream sản phẩm"

    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = receiver_email
    msg["Subject"] = subject
    msg.attach(MIMEText(config.get_random_message(name), "plain", "utf-8"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
            server.login(SENDER_EMAIL, PASSWORD)
            server.sendmail(SENDER_EMAIL, [receiver_email], msg.as_string())
        return True
    except Exception as e:
        safe_receiver = safe_print_string(receiver_email)
        safe_err = safe_print_string(e)
        print(f"  -> [ERROR] Loi gui mail den {safe_receiver}: {safe_err}")
        return False


def main():
    # Chọn dự án chạy
    project = "ciloa"
    if len(sys.argv) > 1 and sys.argv[1].lower() in ["ciloa", "bot_giat"]:
        project = sys.argv[1].lower()
        print(f"[✓] Chạy dự án từ đối số dòng lệnh: {project.upper()}")
    else:
        print("\n👉 CHỌN DỰ ÁN ĐỂ CHẠY GMAIL BOT:")
        print("   [1] CILOA Watch (Đồng hồ)")
        print("   [2] Bột Giặt HARBJOEN")
        choice = input("👉 Nhập số 1 hoặc 2 (Mặc định là 1): ").strip()
        if choice == "2":
            project = "bot_giat"
        else:
            project = "ciloa"

    config.ACTIVE_PROJECT = project
    db_manager.init_db()

    project_display = "Bột Giặt HARBJOEN" if project == "bot_giat" else "CILOA Watch"
    print(f"KHOI DONG EMAIL BOT 24/7 - DỰ ÁN: {project_display.upper()}...")

    if not PASSWORD or PASSWORD == "YOUR_APP_PASSWORD_HERE":
        print("\n[!] LOI CHINH MANG: Ban chua dien Mat khau ung dung (App Password)!")
        print("Vui lau sua file config.py va dien gia tri GMAIL_APP_PASSWORD.\n")
        return

    start_time = time.time()

    while True:
        if time.time() - start_time > 5 * 3600:
            rest_mins = random.uniform(20, 25)
            print(f"\n[!] GMAIL BOT DA CHAY 5 TIENG. DANG NGHI GIAI LAO {rest_mins:.1f} PHUT...")
            time.sleep(rest_mins * 60)
            start_time = time.time()

        pending_count = db_manager.get_pending_email_count()
        lead = db_manager.get_pending_email()
        if not lead:
            print("Het Email can gui. Doi 1 phut de quet lai Database...")
            time.sleep(60)
            continue

        username, email, name = lead
        safe_email = safe_print_string(email)
        safe_name = safe_print_string(name)
        print(f"\n[Con lai: {pending_count} KOC cho gui] Dang gui Email cho: {safe_email} (Ten: {safe_name})")

        if send_email(email, name):
            print("  -> [OK] Da gui Email thanh cong.")
            db_manager.update_email_status(username, 'sent')
            delay = random.uniform(10 * 60, 15 * 60)
            mins, secs = divmod(int(delay), 60)
            print(f"Nghi {mins} phut {secs} giay truoc khi gui mail tiep theo...")
            time.sleep(delay)
        else:
            db_manager.update_email_status(username, 'failed')
            print("  -> Gui Email loi, nhay sang Email tiep theo ngay lap tuc!")
            time.sleep(1)


if __name__ == "__main__":
    main()
