import asyncio
import random
import sys
import io
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import gspread
from google.oauth2.service_account import Credentials
from playwright.async_api import async_playwright
import db_manager
import config

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

# --- CONFIGURATION FOR REMINDERS ---
SHEET_ID = config.SHEET_ID if hasattr(config, 'SHEET_ID') else '1tYwXDpv3rOuYMlZVKYBnyS2QeY3e6aK9KL3c6D0pfN8'
TAB_NAME = config.TAB_NAME if hasattr(config, 'TAB_NAME') else 'CHƯA GỬI YC'
ADMIN_EMAIL = config.GMAIL_USER

async def run_daily_reminders(page, shift_name):
    project = getattr(config, 'ACTIVE_PROJECT', 'ciloa')
    if project == 'mix':
        print("\n[MIX MODE] TIẾN TRÌNH NHẮC NHỞ DỰ ÁN CILOA WATCH:")
        await run_daily_reminders_for_project(page, shift_name, 'ciloa')
        print("\n[MIX MODE] TIẾN TRÌNH NHẮC NHỞ DỰ ÁN BỘT GIẶT HARBJOEN:")
        await run_daily_reminders_for_project(page, shift_name, 'bot_giat')
    else:
        await run_daily_reminders_for_project(page, shift_name, project)

async def run_daily_reminders_for_project(page, shift_name, project):
    # Thiết lập active project để db_manager truy vấn đúng bảng
    config.ACTIVE_PROJECT = project
    project_display = "Bột Giặt HARBJOEN" if project == "bot_giat" else "CILOA Watch"
    print(f"\n[{shift_name.upper()} - {project_display.upper()}] DANG KICH HOAT TIEN TRINH NHAC NHO (6 TIN NHAN / 3 NGAY)...")
    
    # Đọc Sheet
    try:
        # Lấy tab name cho dự án tương ứng
        tab_name = config.TAB_NAME_BOT_GIAT if project == "bot_giat" else config.TAB_NAME
        if not tab_name:
            print(f" -> [CANH BAO] Tab name cho dự án {project.upper()} đang trống trong config.py. Bỏ qua nhắc nhở.")
            return

        scope = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
        creds = Credentials.from_service_account_file(config.SERVICE_ACCOUNT_PATH, scopes=scope)
        client = gspread.authorize(creds)
        sheet = client.open_by_key(SHEET_ID).worksheet(tab_name)
        usernames = [v.strip().replace('@', '') for v in sheet.col_values(1)[1:] if v.strip()]
        print(f" -> Tim thay {len(usernames)} ID trong Sheet ({project_display}).")
        
        # --- BUOC MOI: TU DONG LAM SACH DU LIEU ---
        db_manager.reset_inactive_reminders(usernames)
        
    except Exception as e:
        print(f" -> [LOI] Khong the doc Google Sheet cho {project_display}: {e}")
        return

    today = datetime.date.today().isoformat()
    stubborn_kols = []
    
    # 2. Xu ly tung ID
    for username in usernames:
        reminder = db_manager.get_reminder_status(username)
        count = reminder[0] if reminder else 0
        last_date_shift = reminder[1] if reminder else "" # Luu dang "2026-05-15_morning"
        notified = reminder[2] if reminder else 0
        
        current_run_id = f"{today}_{shift_name}"
        if last_date_shift == current_run_id: continue # Da chay ca nay roi

        lead_info = db_manager.get_lead_by_username(username)
        
        # Truong hop khong co thong tin hoac khong co SĐT
        if not lead_info or not lead_info[1]:
            if notified == 0:
                display_name = lead_info[0] if lead_info else 'Chưa rõ (Chưa crawl)'
                stubborn_kols.append({'username': username, 'name': display_name, 'phone': 'N/A', 'reason': 'no_phone'})
                # Đanh dau la da gui email de khong bi gui tiep o cac ca sau
                db_manager.update_reminder_status(username, count, current_run_id, 1)
            continue
        
        display_name, phone_str = lead_info
        
        # LOGIC 6 TIN NHAN
        if count < 6:
            # Chọn kịch bản tin nhắn tương ứng với dự án
            if project == "bot_giat":
                message_template = config.REMINDER_MESSAGES_BOT_GIAT[count]
            else:
                message_template = config.REMINDER_MESSAGES[count]
                
            phone = phone_str.split(',')[0].strip()
            
            start_time = datetime.datetime.now()
            # Goi ham gui tin nhan voi tham so message tuy chinh
            success = await perform_zalo_send_custom(page, phone, display_name, message_template)
            
            if success:
                db_manager.update_reminder_status(username, count + 1, current_run_id, 0)
            
            # Nghi ngan giua cac tin nhac nho (2-3 phut) - tru di thoi gian go
            elapsed = (datetime.datetime.now() - start_time).total_seconds()
            delay = random.uniform(120, 180)
            actual_sleep = delay - elapsed
            if actual_sleep > 0:
                await asyncio.sleep(actual_sleep)
            
        elif count >= 6 and notified == 0 and shift_name == "morning":
            # Den sang ngay thu 4 (sau 6 lan nhac) ma van con trong Sheet -> Blacklist
            stubborn_kols.append({'username': username, 'name': display_name, 'phone': phone_str, 'reason': 'overdue'})
            db_manager.update_reminder_status(username, count, current_run_id, 1)

    # 3. Gui bao cao neu co
    if stubborn_kols:
        await send_admin_report_async(stubborn_kols, project_display)
    
    print(f"[XONG] Da hoan thanh ca {shift_name} hôm nay ({project_display}).")

async def perform_zalo_send_custom(page, phone, name, message_template):
    try:
        # Kiem tra Zalo con dang nhap khong
        search_input = page.locator("#contact-search-input")
        try:
            await search_input.wait_for(state="visible", timeout=5000)
        except:
            print("  -> [LOI NGHIEM TRONG] Zalo da bi dang xuat! Khong tim thay thanh tim kiem.")
            return "logout"
        
        await search_input.click()
        await search_input.fill("")
        await asyncio.sleep(0.5)
        await search_input.fill(phone)
        await asyncio.sleep(10)
        await page.keyboard.press("Enter")
        await asyncio.sleep(10)
        
        chat_input = page.locator("#richInput")
        try:
            await chat_input.wait_for(state="visible", timeout=8000)
        except:
            print(f"  -> [SKIP] Khong thay Zalo cho {phone}")
            return False
        
        try:
            message = message_template.format(name=name)
        except Exception:
            message = message_template
        await chat_input.click()
        
        # --- GO TAY BANG BAN PHIM LOW-LEVEL SIEU ON DINH ---
        lines = message.split('\n')
        for i, line in enumerate(lines):
            if line:
                for char in line:
                    await page.keyboard.type(char)
                    # Go tung phim cach nhau 60ms den 180ms (toc do nguoi that)
                    await asyncio.sleep(random.uniform(0.06, 0.18))
            if i < len(lines) - 1:
                # Xuong dong bang Shift + Enter de khong bi gui non
                await page.keyboard.press("Shift+Enter")
                await asyncio.sleep(0.2)
                
        await asyncio.sleep(1.5)
        await page.keyboard.press("Enter")
        await asyncio.sleep(0.5)
        try:
            await page.locator('div[data-translate-title="STR_SEND"], div[icon="send"], .btn-send').click(timeout=1000)
        except: pass
        await asyncio.sleep(3)
        print(f"  -> [OK] Da nhac Zalo cho {name} ({phone})")
        return True
    except Exception as e:
        print(f"  -> [ERROR] Loi Zalo {phone}: {e}")
        return False

async def send_admin_report_async(stubborn_kols, project_display):
    print(f" -> Dang gui bao cao Admin ({len(stubborn_kols)} ca can xu ly) cho {project_display}...")
    try:
        msg = MIMEMultipart()
        msg['From'] = config.GMAIL_USER
        msg['To'] = ADMIN_EMAIL
        msg['Subject'] = f"[DANH SÁCH ĐEN {project_display.upper()}] KOL quá hạn gửi mẫu"
        
        body = f"Chào bạn, đây là danh sách KOL ({project_display}) đã được nhắc nhở 6 lần (3 ngày) nhưng vẫn chưa gửi yêu cầu mẫu:\n\n"
        reminded_6 = [k for k in stubborn_kols if k['reason'] == 'overdue']
        no_phone = [k for k in stubborn_kols if k['reason'] == 'no_phone']
        
        if reminded_6:
            body += "--- DANH SÁCH ĐEN (Đã nhắc 6 lần - Cần hủy hợp tác) ---\n"
            for kol in reminded_6:
                body += f"- ID: @{kol['username']} | Tên: {kol['name']} | SĐT: {kol['phone']}\n"
            body += "\n"
        if no_phone:
            body += "--- CHƯA CÓ THÔNG TIN LIÊN LẠC (Cần kiểm tra lại) ---\n"
            for kol in no_phone:
                body += f"- ID: @{kol['username']} | Tên: {kol['name']}\n"
            body += "\n"
        body += "Vui lòng xử lý trên hệ thống.\nTrân trọng!"
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        with smtplib.SMTP('smtp.gmail.com', 587, timeout=10) as server:
            server.starttls()
            server.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
            server.sendmail(config.GMAIL_USER, ADMIN_EMAIL, msg.as_string())
        print(f" -> [OK] Da gui bao cao email den Admin cho {project_display}.")
    except Exception as e:
        print(f" -> [LOI] Khong gui duoc email bao cao cho {project_display}: {e}")

async def run_zalo():
    # Bước 0: Chọn dự án chạy
    project = "ciloa"
    reminder_only = False

    if len(sys.argv) > 1 and sys.argv[1].lower() in ["ciloa", "bot_giat", "mix"]:
        project = sys.argv[1].lower()
        print(f"[✓] Chạy dự án từ đối số dòng lệnh: {project.upper()}")
    else:
        print("\n👉 CHỌN DỰ ÁN ĐỂ CHẠY ZALO BOT:")
        print("   [1] CILOA Watch (Đồng hồ)")
        print("   [2] Bột Giặt HARBJOEN")
        print("   [3] Chạy XEN KẼ cả 2 dự án (MIX)")
        choice = input("👉 Nhập số 1, 2 hoặc 3 (Mặc định là 1): ").strip()
        if choice == "2":
            project = "bot_giat"
        elif choice == "3":
            project = "mix"
        else:
            project = "ciloa"

    # Bước 0b: Chọn chế độ vận hành
    if "--reminder-only" in sys.argv:
        reminder_only = True
        print("[✓] Chế độ: CHỈ CHẠY NHẮC NHỞ (từ đối số dòng lệnh)")
    else:
        print("\n👉 CHỌN CHẾ ĐỘ VẬN HÀNH:")
        print("   [1] Đầy đủ   - Vừa gửi outreach tiếp cận mới, vừa nhắc nhở lúc 9:30 & 16:30")
        print("   [2] Nhắc nhở - CHỈ chạy nhắc nhở vào 2 khung giờ 9:30 & 16:30, không gửi outreach")
        mode_choice = input("👉 Nhập số 1 hoặc 2 (Mặc định là 1): ").strip()
        if mode_choice == "2":
            reminder_only = True

    config.ACTIVE_PROJECT = project
    db_manager.init_db()

    project_display = "MIX (Xen kẽ CILOA & HARBJOEN)" if project == "mix" else ("Bột Giặt HARBJOEN" if project == "bot_giat" else "CILOA Watch")
    mode_display = "CHỈ NHẮC NHỞ (9:30 & 16:30)" if reminder_only else "OUTREACH + 2 SHIFTS REMINDER"
    print(f"KHOI DONG SIÊU BOT ZALO - DỰ ÁN: {project_display.upper()} ({mode_display})...")
    
    last_reminder_run_id = ""
    active_mix_project = "ciloa"  # Lượt dự án hiện tại khi chạy MIX

    async with async_playwright() as p:
        user_data_dir = config.ZALO_PROFILE_PATH
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            args=["--disable-notifications"],
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://chat.zalo.me/")
        
        try:
            await page.wait_for_selector("#contact-search-input", timeout=15000)
        except:
            print("Vui lòng đăng nhập Zalo!")
            await page.wait_for_selector("#contact-search-input", timeout=60000)

        consecutive_failures = 0
        while True:
            # --- 1. CHECK DAILY REMINDER (2 Ca: 9:30 va 16:30) ---
            now = datetime.datetime.now()
            today_str = now.date().isoformat()
            
            morning_time = now.replace(hour=9, minute=30, second=0, microsecond=0)
            afternoon_time = now.replace(hour=16, minute=30, second=0, microsecond=0)
            
            current_shift = ""
            if now >= afternoon_time:
                current_shift = "afternoon"
            elif now >= morning_time:
                current_shift = "morning"
            
            # Đảm bảo nhắc nhở chạy đúng dự án
            if current_shift and last_reminder_run_id != f"{today_str}_{current_shift}":
                config.ACTIVE_PROJECT = project
                await run_daily_reminders(page, current_shift)
                last_reminder_run_id = f"{today_str}_{current_shift}"
                try:
                    await page.locator("#contact-search-input").fill("")
                    await asyncio.sleep(1)
                    await page.locator('[title="My Documents"], [title*="Document"]').first.click(timeout=3000)
                except: pass
            
            # Khôi phục trạng thái project chính sau khi gửi nhắc nhở
            config.ACTIVE_PROJECT = project

            # --- 2. CHẾ ĐỘ CHỈ NHẮC NHỞ: Bỏ qua Outreach, ngủ chờ ca tiếp theo ---
            if reminder_only:
                if now < morning_time:
                    wait_secs = (morning_time - now).total_seconds()
                    next_shift_info = f"ca sáng 09:30 (còn {int(wait_secs // 3600)}h {int((wait_secs % 3600) // 60)}p)"
                elif now < afternoon_time:
                    wait_secs = (afternoon_time - now).total_seconds()
                    next_shift_info = f"ca chiều 16:30 (còn {int(wait_secs // 3600)}h {int((wait_secs % 3600) // 60)}p)"
                else:
                    tomorrow_morning = (now + datetime.timedelta(days=1)).replace(hour=9, minute=30, second=0, microsecond=0)
                    wait_secs = (tomorrow_morning - now).total_seconds()
                    next_shift_info = f"ca sáng mai 09:30 (còn {int(wait_secs // 3600)}h {int((wait_secs % 3600) // 60)}p)"
                print(f"  [{now.strftime('%H:%M')}] [CHỈ NHẮC NHỞ] Đang chờ {next_shift_info}...")
                await asyncio.sleep(60)
                continue

            # --- 3. CHECK NORMAL OUTREACH ---
            chosen_project = project
            lead = None
            pending_count = 0
            
            if project == "mix":
                # Thử lấy lead của dự án theo lượt (active_mix_project)
                config.ACTIVE_PROJECT = active_mix_project
                p_count = db_manager.get_pending_zalo_count()
                if p_count > 0:
                    lead = db_manager.get_pending_zalo()
                    chosen_project = active_mix_project
                    pending_count = p_count
                else:
                    # Nếu hết lead, kiểm tra dự án còn lại
                    other_project = "bot_giat" if active_mix_project == "ciloa" else "ciloa"
                    config.ACTIVE_PROJECT = other_project
                    p_count = db_manager.get_pending_zalo_count()
                    if p_count > 0:
                        lead = db_manager.get_pending_zalo()
                        chosen_project = other_project
                        pending_count = p_count
                        
                if not lead:
                    print(f"[{now.strftime('%H:%M')}] Cả 2 dự án (CILOA & HARBJOEN) đều hết lead chờ gửi Zalo.")
                    await asyncio.sleep(60)
                    continue
                    
                # Hoán đổi dự án cho lượt sau
                active_mix_project = "bot_giat" if chosen_project == "ciloa" else "ciloa"
                config.ACTIVE_PROJECT = chosen_project
                
            else:
                pending_count = db_manager.get_pending_zalo_count()
                lead = db_manager.get_pending_zalo()
                chosen_project = project
                
                if not lead:
                    print(f"[{now.strftime('%H:%M')}] Dự án {project.upper()} hết lead chờ gửi Zalo...")
                    await asyncio.sleep(60)
                    continue
            
            username, phone_str, name = lead
            phones = [p.strip() for p in phone_str.split(',') if p.strip()]
            current_project_name = "Bột Giặt HARBJOEN" if chosen_project == "bot_giat" else "CILOA Watch"
            print(f"\n[Còn {pending_count} lead] Đang xử lý outreach ({current_project_name}): {name}")
            
            any_success = False
            sent_phone = None
            is_logout = False
            start_time = datetime.datetime.now()
            
            # Chọn kịch bản tin nhắn tương ứng với dự án đang gửi
            if chosen_project == "bot_giat":
                message_content = config.get_random_message_bot_giat(name)
            else:
                message_content = config.get_random_message(name)
            
            phone = random.choice(phones) if phones else None
            if phone:
                success = await perform_zalo_send_custom(page, phone, name, message_content)
                if success == "logout":
                    is_logout = True
                elif success:
                    any_success = True
                    sent_phone = phone
                    db_manager.update_zalo_status(username, 'sent', phone)
            
            if is_logout:
                print("\n[LOI CHI MANG] Zalo da bi dang xuat! Bot dung hoat dong de bao ve database.")
                sys.exit(1)
                
            if any_success:
                consecutive_failures = 0
            else:
                db_manager.update_zalo_status(username, 'failed')
                consecutive_failures += 1
                print(f"  [CANH BAO] Gui that bai {consecutive_failures}/5 ca lien tiep.")
                if consecutive_failures >= 5:
                    print("\n[LOI CHI MANG] Phat hien 5 ca that bai lien tiep! Zalo co the da bi dang xuat hoac bi chan. Bot dung hoat dong de bao ve database.")
                    sys.exit(1)

            # Dọn dẹp ô tìm kiếm
            try:
                await page.locator("#contact-search-input").fill("")
                await page.locator('[title="My Documents"], [title*="Document"]').first.click(timeout=3000)
            except: pass
            
            # --- LUON LUON CHO DU TRE (DU THANH CONG HAY THAT BAI) ---
            elapsed = (datetime.datetime.now() - start_time).total_seconds()
            
            # Nghỉ ngẫu nhiên 25 - 30 phút cho tất cả các chế độ (kể cả MIX)
            delay = random.uniform(25 * 60, 30 * 60)
                
            actual_sleep = delay - elapsed
            
            if actual_sleep > 0:
                print(f"  -> Da tieu ton: {int(elapsed)}s. Nghi con lai: {int(actual_sleep/60)} phut...")
                await asyncio.sleep(actual_sleep)
            else:
                print(f"  -> Da tieu ton: {int(elapsed)}s. Khong can nghi them.")

if __name__ == "__main__":
    asyncio.run(run_zalo())
