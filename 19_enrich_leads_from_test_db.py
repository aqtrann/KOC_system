import asyncio
import random
import re
import os
import sys
import io
import time
import json
import sqlite3
from datetime import datetime, timedelta, time as dt_time
from playwright.async_api import async_playwright
from rich.console import Console
from rich.panel import Panel
import unicodedata
from phone_utils import extract_contacts as decode_contacts

console = Console()
import db_manager
import config

# Đảm bảo hiển thị tiếng Việt chuẩn trên Windows CMD
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

DB_TEST_PATH = "koc_leads_test.db"
DB_MAIN_PATH = config.DB_PATH

def extract_contacts(bio):
    return decode_contacts(bio)
def parse_count_text(value):
    value = value.lower().replace(',', '.').strip()
    try:
        if 'k' in value:
            return int(float(value.replace('k', '').strip()) * 1000)
        if 'm' in value:
            return int(float(value.replace('m', '').strip()) * 1000000)
        return int(re.sub(r'[^0-9]', '', value) or 0)
    except Exception:
        return 0

STATE_FILE = "phone_extraction_state.json"
DAILY_PHONE_LIMIT = 120
DAILY_STOP_TIME = dt_time(23, 59)

def get_working_date(dt=None):
    dt = dt or datetime.now()
    return dt.date().isoformat()

def load_daily_state():
    if not os.path.exists(STATE_FILE):
        return {"date": get_working_date(), "phone_count": 0}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
        if "date" not in state or "phone_count" not in state:
            raise ValueError
        return state
    except Exception:
        return {"date": get_working_date(), "phone_count": 0}

def save_daily_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)

def init_daily_state():
    today = get_working_date()
    state = load_daily_state()
    if state["date"] != today:
        state = {"date": today, "phone_count": 0}
        save_daily_state(state)
    return state

def can_start_today():
    now = datetime.now()
    if now.time() >= DAILY_STOP_TIME:
        return False, "Đã quá 23:59. Chờ ngày mai để chạy tiếp."
    return True, None

def is_end_of_day():
    return datetime.now().time() >= DAILY_STOP_TIME

async def fetch_and_enrich_profile(page, username, gmv, products_sold):
    url = f"https://www.tiktok.com/@{username}"
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(random.uniform(2.0, 4.0))
        
        # Đọc dữ liệu từ __NEXT_DATA__
        data = await page.evaluate("() => { const nextEl = document.getElementById('__NEXT_DATA__'); if (nextEl) { try { return JSON.parse(nextEl.textContent); } catch(e) {} } return null; }")
        
        followers = 0
        following = 0
        likes = 0
        videos = 0
        display_name = ""
        bio = ""
        verified = False
        is_live = "offline"
        
        if data:
            u = data.get("props", {}).get("pageProps", {}).get("userInfo", {}).get("user", {})
            st = data.get("props", {}).get("pageProps", {}).get("userInfo", {}).get("stats", {})
            followers = st.get("followerCount", 0)
            likes = st.get("heartCount", st.get("diggCount", 0))
            display_name = u.get("nickname", username)
            bio = u.get("signature", "")
            verified = u.get("verified", False)
            following = st.get("followingCount", 0)
            videos = st.get("videoCount", 0)
            room_id = str(u.get("roomId", "0"))
            if room_id not in ("0", "", "None", None):
                is_live = "LIVE"
        else:
            # Fallback đọc DOM trực tiếp bằng Playwright locators
            try:
                display_name = await page.locator('[data-e2e="user-title"]').first.inner_text(timeout=3000)
            except Exception:
                display_name = username
            try:
                bio = await page.locator('[data-e2e="user-bio"]').first.inner_text(timeout=3000)
            except Exception:
                bio = ""
            try:
                f_str = await page.locator('[data-e2e="followers-count"]').first.inner_text(timeout=3000)
                followers = parse_count_text(f_str)
            except Exception:
                followers = 0
            try:
                l_str = await page.locator('[data-e2e="likes-count"]').first.inner_text(timeout=3000)
                likes = parse_count_text(l_str)
            except Exception:
                likes = 0
                
            if any(k in bio.lower() for k in ["live", "trực tiếp", "phat truc tiep"]):
                is_live = "LIVE"
                
        phone, email = extract_contacts(bio)
        
        # Lưu vào Database gốc (ciloa_leads.db)
        added = db_manager.add_lead(
            username, display_name, url, followers, following, likes, videos, bio, verified, phone, email, is_live, gmv, products_sold
        )
        
        if added:
            live_tag = " [bold red][LIVE][/bold red]" if is_live == "LIVE" else ""
            if phone or email:
                console.print(f"  [bold green][✓] Đã bóc tách thành công:[/bold green] [cyan]@{username}[/cyan]{live_tag} (SĐT: {phone}, Email: {email})")
            else:
                console.print(f"  [yellow][✓] Đã bóc tách (Chưa có SĐT):[/yellow] [dim]@{username}[/dim]{live_tag}")
            return True, phone
        else:
            console.print(f"  [dim][!] Trùng lặp hoặc lỗi ghi CSDL gốc: @{username}[/dim]")
            return False, None
            
    except Exception as e:
        console.print(f"  [red][!] Lỗi khi quét profile @{username}: {e}[/red]")
        return False, None

def get_test_leads():
    """Lấy danh sách các KOC chưa xử lý từ DB Test từ cả 2 bảng"""
    leads = []
    if not os.path.exists(DB_TEST_PATH):
        return leads
    conn = sqlite3.connect(DB_TEST_PATH)
    c = conn.cursor()
    # 1. Đọc dự án ciloa (leads_test_ciloa)
    try:
        c.execute("SELECT username, display_name, gmv, products_sold FROM leads_test_ciloa")
        for row in c.fetchall():
            leads.append((row[0], row[1], row[2], row[3], 'ciloa'))
    except Exception:
        pass
    # 2. Đọc dự án bot_giat (leads_test_harbjoen)
    try:
        c.execute("SELECT username, display_name, gmv, products_sold FROM leads_test_harbjoen")
        for row in c.fetchall():
            leads.append((row[0], row[1], row[2], row[3], 'bot_giat'))
    except Exception:
        pass
    conn.close()
    return leads

def remove_from_test_db(username, project):
    """Xóa KOC khỏi DB Test sau khi đã xử lý xong để dọn dẹp bộ nhớ"""
    conn = sqlite3.connect(DB_TEST_PATH)
    c = conn.cursor()
    table = "leads_test_harbjoen" if project == "bot_giat" else "leads_test_ciloa"
    c.execute(f"DELETE FROM {table} WHERE username = ?", (username,))
    conn.commit()
    conn.close()


async def simulate_human_browse(page, duration):
    """Trong thời gian `duration` giây, mô phỏng hành vi lướt trang của người thật bằng cách cuộn và di chuột.
    Giúp bot trông tự nhiên trong khoảng nghỉ ngắn và nghỉ sâu.
    """
    start = time.perf_counter()
    end = start + max(0, float(duration))
    try:
        while time.perf_counter() < end:
            # Di chuyển chuột ngẫu nhiên
            try:
                if random.random() < 0.7:
                    x = random.randint(100, 1100)
                    y = random.randint(100, 700)
                    await page.mouse.move(x, y, steps=random.randint(5, 15))
            except Exception:
                pass

            # Cuộn trang 1 lần (dương = xuống)
            try:
                dy = random.randint(200, 800)
                await page.mouse.wheel(0, dy)
            except Exception:
                pass

            # Nghỉ ngắn giữa các hành động (giả tốc độ người thật)
            await asyncio.sleep(random.uniform(1.0, 4.0))

        # Kết thúc: di chuột về giữa màn hình để ổn định
        try:
            await page.mouse.move(640, 400)
        except Exception:
            pass
    except Exception:
        # Nếu có lỗi bất ngờ, fallback về sleep thông thường
        await asyncio.sleep(duration)

async def main():
    db_manager.init_db()
    
    console.print(Panel.fit(
        "[bold green]SIÊU BOT GIẢI MÃ & BỒI ĐẮP THÔNG TIN KOC (PROFILE ENRICHMENT)[/bold green]\n"
        "[yellow]► Nguồn: Đọc các ID từ DB Test (koc_leads_test.db) đã quét được từ cả 2 bảng.\n"
        "► Tác vụ: Vào trang cá nhân của từng ID -> Lấy Followers, Bio, SĐT Giải mã, Email.\n"
        "► Đích đến: Đẩy data sạch vào DB Gốc (koc_leads.db) để các Zalo Bot & Inbox Bot tự chạy tiếp.[/yellow]"
    ))
    
    can_run, msg = can_start_today()
    if not can_run:
        console.print(f"[bold yellow][!] {msg}[/bold yellow]")
        return

    state = init_daily_state()
    phone_count = state["phone_count"]

    test_leads = get_test_leads()
    if not test_leads:
        console.print("[bold red][!] Không tìm thấy KOC nào trong cơ sở dữ liệu test (koc_leads_test.db)![/bold red]")
        return
        
    console.print(f"[bold cyan][▸] Phát hiện tổng cộng {len(test_leads)} KOC cần bồi đắp thông tin...[/bold cyan]")
    
    async with async_playwright() as p:
        user_data_dir = config.TIKTOK_PROFILE_PATH
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--disable-notifications"],
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()
        
        # Stealth
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            delete window.__playwright;
            delete window.__pw_manual;
        """)
        
        await page.goto("https://www.tiktok.com")
        await asyncio.sleep(5)
        
        # Kiểm tra đăng nhập
        is_logged_in = False
        try:
            await page.wait_for_selector('[data-e2e="profile-icon"]', timeout=5000)
            is_logged_in = True
            console.print("[bold green][✓] Đã nhận diện phiên đăng nhập TikTok thành công.[/bold green]")
        except:
            console.print("\n[bold red][!] CHƯA ĐĂNG NHẬP HOẶC PHIÊN HẾT HẠN.[/bold red]")
            console.print("    -> Bạn có 60 giây để quét mã QR đăng nhập trên Chrome...")
            await asyncio.sleep(60)
            
        processed_count = 0
        success_count = 0
        
        for idx, (username, display_name, gmv, products_sold, project) in enumerate(test_leads, 1):
            project_name = "Bột Giặt HARBJOEN" if project == "bot_giat" else "CILOA Watch"
            console.print(f"\n[bold yellow]⌛ [{idx}/{len(test_leads)}] Đang bồi đắp KOC: @{username} ({display_name}) [{project_name}][/bold yellow]")
            
            # Đặt dự án hoạt động động
            config.ACTIVE_PROJECT = project
            
            # Kiểm tra xem ID này đã tồn tại trong DB gốc chưa để tránh spam quét
            if db_manager.exists(username):
                console.print(f"  [skip] @{username} đã tồn tại trong DB Gốc ({project_name}) từ trước. Đang dọn dẹp DB Test...")
                remove_from_test_db(username, project)
                continue
                
            # Tiến hành cào thông tin trang cá nhân
            added, phone = await fetch_and_enrich_profile(page, username, gmv, products_sold)
            
            if added:
                success_count += 1
                if phone:
                    phone_count += 1
                    save_daily_state({"date": state["date"], "phone_count": phone_count})
                    console.print(f"  [bold cyan][🔢] Tổng số điện thoại hôm nay: {phone_count}/{DAILY_PHONE_LIMIT}[/bold cyan]")

            # Cho dù thành công hay thất bại (như KOC bị xóa kênh, đổi tên), ta cũng xóa khỏi DB test để tránh nghẽn
            remove_from_test_db(username, project)
            processed_count += 1

            if phone_count >= DAILY_PHONE_LIMIT:
                console.print(f"\n[bold red][STOP] Đã đạt {DAILY_PHONE_LIMIT} số điện thoại hôm nay. Dừng lại và tắt tool.[/bold red]")
                break

            if is_end_of_day():
                console.print("\n[bold red][STOP] Đã đến 23:59. Dừng hôm nay và tắt tool.[/bold red]")
                break

            # Nghỉ ngơi giữa các profile chống bị chặn IP (15 - 30 giây ngẫu nhiên)
            sleep_time = random.uniform(15, 30)
            console.print(f"  [⏳] Nghỉ xả hơi {sleep_time:.1f} giây chống khóa tài khoản...")
            await simulate_human_browse(page, sleep_time)
            
            # Cứ mỗi 15 profile thì nghỉ sâu 2-3 phút
            if processed_count > 0 and processed_count % 15 == 0:
                deep_sleep = random.uniform(120, 180)
                console.print(f"\n[bold magenta][!] Đã duyệt qua 15 KOC liên tiếp. Nghỉ sâu {deep_sleep/60:.1f} phút để an toàn...[/bold magenta]")
                await simulate_human_browse(page, deep_sleep)
                
        console.print(Panel.fit(
            f"[bold green]🎉 HOÀN THÀNH TIẾN TRÌNH BỒI ĐẮP THÔNG TIN KOC![/bold green]\n"
            f"[white]• Tổng số KOC đã xử lý: {processed_count}\n"
            f"• Số KOC thêm mới vào DB gốc thành công: {success_count}\n"
            f"• Cơ sở dữ liệu gốc hiện tại: {db_manager.get_pending_zalo_count()} tin nhắn Zalo đang chờ gửi.[/white]"
        ))
        
        await context.close()
        
        # Tự động tắt tool và thoát hoàn toàn
        console.print("[bold green]▸ Trình duyệt đã đóng. Tự động thoát chương trình...[/bold green]")
        sys.exit(0)

if __name__ == "__main__":
    asyncio.run(main())
