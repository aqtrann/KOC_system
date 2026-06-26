import asyncio
import random
import re
import os
import sys
import io
from urllib.parse import quote_plus
from playwright.async_api import async_playwright
from rich.console import Console
from rich.panel import Panel
import unicodedata

console = Console()
import db_manager
import config
from phone_utils import extract_contacts as decode_contacts

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

db_manager.init_db()

KEYWORD_BATCHES = {
    "1. Thời trang": [
        "review thời trang", "review quần áo", "review outfit",
        "haul thời trang", "review local brand thời trang",
        "đánh giá shop thời trang", "phối đồ thời trang nam", "phối đồ thời trang nữ",
        "review đồ nam giá rẻ", "phong cách nam hàn quốc", "phong cách nữ hàn quốc",
        "outfit đi học", "outfit đi làm", "outfit đi chơi", "cách phối đồ nam",
        "cách phối đồ nữ", "thời trang sinh viên", "xu hướng thời trang 2026"
    ],
    "2. Phụ kiện": [
        "review phụ kiện nam", "review phụ kiện nữ", "review túi xách", "review giày sneaker",
        "review trang sức", "review thắt lưng nam", "review ví da nam", "review kính mắt",
        "phụ kiện giá rẻ", "phụ kiện thời trang nam", "phụ kiện thời trang nữ", 
        "phối đồ với đồng hồ"
    ],
    "3. Đồng hồ": [
        "review đồng hồ", "review đồng hồ tiktok", "review đồng hồ nam", "review đồng hồ nữ",
        "review đồng hồ giá rẻ", "review đồng hồ dưới 500k", "review đồng hồ dưới 1 triệu",
        "review đồng hồ local brand", "review đồng hồ casio", "review đồng hồ cặp",
        "đánh giá đồng hồ", "test đồng hồ", "so sánh đồng hồ", "trên tay đồng hồ",
        "unbox đồng hồ", "mở hộp đồng hồ", "đập hộp đồng hồ",
        "đồng hồ nên mua", "đồng hồ đáng mua", "top đồng hồ giá rẻ"
    ],
    "4. KOC & Livestream": [
        "livestream đồng hồ", "live bán đồng hồ", "KOC đồng hồ", "booking KOC",
        "affiliate đồng hồ", "đồng hồ bán chạy tiktok shop", "KOC thời trang",
        "KOC phụ kiện", "livestream thời trang", "booking KOC thời trang"
    ]
}

SESSION_FILE = "tiktok_session.json"
MIN_LIKES = 25000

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


def extract_contacts(bio):
    return decode_contacts(bio)

async def fetch_profile(page, username):
    url = f"https://www.tiktok.com/@{username}"
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(random.uniform(2.0, 4.0))
        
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
            if likes < MIN_LIKES: return False
            
            display_name = u.get("nickname", username)
            bio = u.get("signature", "")
            verified = u.get("verified", False)
            following = st.get("followingCount", 0)
            videos = st.get("videoCount", 0)
            room_id = str(u.get("roomId", "0"))
            if room_id not in ("0", "", "None", None):
                is_live = "LIVE"
        else:
            # Fallback DOM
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
                
            if likes < MIN_LIKES: 
                return False
        phone, email = extract_contacts(bio)
        
        # Luu thong tin vao CSDL, bao gom ca nhung truong hop khong co SDT/Email de quan ly duoc tat ca data
        added = db_manager.add_lead(username, display_name, url, followers, following, likes, videos, bio, verified, phone, email, is_live)
        if added:
            live_tag = " [bold red][LIVE][/bold red]" if is_live == "LIVE" else ""
            if phone or email:
                console.print(f"  [bold green][+][/bold green] Đã bóc tách: [cyan]@{username}[/cyan]{live_tag} (SĐT: {phone}, Email: {email})")
            else:
                console.print(f"  [dim][o][/dim] Đã thu thập (chưa có liên hệ): [dim]@{username}[/dim]{live_tag}")
        return True
    except Exception:
        pass
    return False

async def search_keyword(page, url, label):
    console.print(f"\n[bold yellow][>>][/bold yellow] Bắt đầu tìm kiếm: [bold]{label}[/bold]")
    seen_in_page = set()
    
    def extract_ids_recursively(obj, ids_set):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("unique_id", "uniqueId", "display_id") and isinstance(v, str) and v:
                    ids_set.add(v)
                else:
                    extract_ids_recursively(v, ids_set)
        elif isinstance(obj, list):
            for item in obj:
                extract_ids_recursively(item, ids_set)

    async def on_response(response):
        try:
            if "api/search" in response.url:
                body = await response.json()
                extract_ids_recursively(body, seen_in_page)
        except Exception:
            pass

    page.on("response", on_response)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        await asyncio.sleep(2)
        
        # Di chuyển chuột ra giữa màn hình để đảm bảo cuộn đúng danh sách kết quả
        try: 
            await page.mouse.move(640, 400)
            await asyncio.sleep(0.5)
        except: pass

        for i in range(2): # cuon 2 lan de nhe trang hon, tranh bi tiktok nghi ngo spam
            # 1. Kiểm tra và đóng popup đăng nhập nếu có (nó hay chặn cuộn)
            try:
                close_btn = page.locator('div[data-e2e="modal-close-inner-button"], [aria-label="Close"], .tiktok-17f67d6-DivCloseContainer').first
                if await close_btn.is_visible(timeout=500):
                    await close_btn.click()
                    console.print("    [dim]- Đã đóng popup chặn màn hình...[/dim]")
            except: pass

            # 2. Thực hiện cuộn chuột ở giữa màn hình
            for _ in range(5):
                await page.mouse.wheel(0, random.randint(600, 900))
                await asyncio.sleep(0.3)
            
            await asyncio.sleep(random.uniform(2.5, 4.0)) # Nghỉ để chờ nạp data
            console.print(f"    [dim]- Đang cuộn trang ({i+1}/2)...[/dim]", end="\r")
            
            # Nếu thấy đã load đủ nhiều hoặc không load thêm được nữa thì có thể dừng sớm (tùy chọn)
    except Exception:
        pass
    finally:
        page.remove_listener("response", on_response)
        
    console.print(f"\n  [bold cyan][-][/bold cyan] Đã tìm thấy [bold]{len(seen_in_page)}[/bold] tài khoản. Đang vào từng profile để bóc SĐT...")
    profile_check_count = 0
    for uname in seen_in_page:
        if db_manager.exists(uname):
            continue
            
        # NGHI CA NHAN NHOM DE GIAN CACH CHONG BLOCK TI TIENG
        profile_check_count += 1
        if profile_check_count > 1 and profile_check_count % 12 == 0:
            rest_secs = random.uniform(45, 90)
            console.print(f"\n  [bold yellow][!][/bold yellow] Đã quét {profile_check_count} profile liên tục. Nghỉ xả hơi {rest_secs:.1f} giây tránh TikTok chặn...")
            await asyncio.sleep(rest_secs)
            
        await fetch_profile(page, uname)



async def run_crawler():
    console.print(Panel.fit("[bold cyan]KHOI DONG TIKTOK CRAWLER 24/7[/bold cyan]\n[white]Hệ thống đang chạy nền, tự động bóc tách SĐT & Email KOC...[/white]", border_style="cyan"))
    async with async_playwright() as p:
        # Su dung launch_persistent_context de luu session giong het trinh duyet that
        user_data_dir = config.TIKTOK_PROFILE_PATH
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--disable-notifications"],
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()
        
        await page.goto("https://www.tiktok.com")
        
        # Kiem tra xem da dang nhap chua (check su ton tai cua avatar hoac nut Profile)
        is_logged_in = False
        try:
            # Thu tim element chi co khi da dang nhap
            await page.wait_for_selector('[data-e2e="profile-icon"]', timeout=5000)
            is_logged_in = True
            console.print("[bold green][✓] Đã nhận diện phiên đăng nhập TikTok từ trước.[/bold green]")
        except:
            console.print("\n[bold red][!] CHƯA ĐĂNG NHẬP HOẶC PHIÊN HẾT HẠN.[/bold red]")
            console.print("    -> Bạn có 60 giây để quét mã QR hoặc đăng nhập ngay bây giờ...")
            await asyncio.sleep(60)
        
        import time
        start_time = time.time()
        

        
        while True: # Vong lap vo han 24/7
            console.print("\n[bold green]=== BẮT ĐẦU CHU KỲ MỚI (CHẠY THEO THỨ TỰ ƯU TIÊN NHÓM) ===[/bold green]")
            for batch_name, keywords in KEYWORD_BATCHES.items():
                console.print(f"\n[bold yellow]>> ĐANG CHẠY NHÓM: {batch_name} ({len(keywords)} từ khóa) <<[/bold yellow]")
                
                # Copy list de tranh xao tron list goc
                batch_keywords = list(keywords)
                random.shuffle(batch_keywords)
                console.print(f"[dim]Đã xáo trộn ngẫu nhiên thứ tự các từ khóa trong nhóm {batch_name}[/dim]")
                
                for kw in batch_keywords:
                    if time.time() - start_time > 5 * 3600:
                        rest_mins = random.uniform(20, 25)
                        console.print(f"\n[bold red][!] HỆ THỐNG ĐÃ CHẠY 5 TIẾNG. ĐANG NGHỈ GIẢI LAO {rest_mins:.1f} PHÚT ĐỂ GIỐNG NGƯỜI THẬT...[/bold red]")
                        await asyncio.sleep(rest_mins * 60)
                        start_time = time.time()
                        
                    safe_kw = quote_plus(kw)

                    # 2. Tab VIDEO
                    await search_keyword(page, f"https://www.tiktok.com/search/video?q={safe_kw}", f"{kw} (Tab VIDEO)")
                    await asyncio.sleep(random.uniform(5, 8))
                    
                    # 3. Tab LIVE
                    await search_keyword(page, f"https://www.tiktok.com/search/live?q={safe_kw}", f"{kw} (Tab LIVE)")
                    
                    # Nghi 10-15 phut moi tu khoa de bao ve IP an toan tuyet doi
                    delay_mins = random.uniform(10, 15)
                    console.print(f"\n[bold magenta]Nghỉ {delay_mins:.1f} phút trước khi quét từ khóa tiếp theo để chống Spam...[/bold magenta]")
                    await asyncio.sleep(delay_mins * 60)
            
            console.print("\n[bold green]Đã quét xong toàn bộ các nhóm. Bắt đầu lặp lại từ đầu...[/bold green]\n")

if __name__ == "__main__":
    asyncio.run(run_crawler())
