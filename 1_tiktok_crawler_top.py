import asyncio
import random
import re
import os
import sys
import io
from playwright.async_api import async_playwright
from rich.console import Console
from rich.panel import Panel
import unicodedata
from phone_utils import extract_contacts as decode_contacts

console = Console()
import db_manager
import config

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

db_manager.init_db()

# Giữ nguyên danh sách từ khóa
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

MIN_FOLLOWERS = 3000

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
            if followers < MIN_FOLLOWERS: return False
            
            display_name = u.get("nickname", username)
            bio = u.get("signature", "")
            verified = u.get("verified", False)
            following = st.get("followingCount", 0)
            likes = st.get("heartCount", st.get("diggCount", 0))
            videos = st.get("videoCount", 0)
            room_id = str(u.get("roomId", "0"))
            if room_id not in ("0", "", "None", None):
                is_live = "LIVE"
        else:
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
                f_str = f_str.lower().replace(',', '.')
                if 'k' in f_str: followers = int(float(f_str.replace('k', '')) * 1000)
                elif 'm' in f_str: followers = int(float(f_str.replace('m', '')) * 1000000)
                else: followers = int(f_str)
            except Exception:
                followers = 0
                
            if any(k in bio.lower() for k in ["live", "trực tiếp", "phat truc tiep"]):
                is_live = "LIVE"
                
            if followers < MIN_FOLLOWERS: 
                return False
        phone, email = extract_contacts(bio)
        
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
        
        try: 
            await page.mouse.move(640, 400)
            await asyncio.sleep(0.5)
        except: pass

        for i in range(3): # cuon 3 lan
            try:
                close_btn = page.locator('div[data-e2e="modal-close-inner-button"], [aria-label="Close"], .tiktok-17f67d6-DivCloseContainer').first
                if await close_btn.is_visible(timeout=500):
                    await close_btn.click()
                    console.print("    [dim]- Đã đóng popup chặn màn hình...[/dim]")
            except: pass

            for _ in range(5):
                await page.mouse.wheel(0, random.randint(600, 900))
                await asyncio.sleep(0.3)
            
            await asyncio.sleep(random.uniform(2.5, 4.0)) 
            console.print(f"    [dim]- Đang cuộn trang ({i+1}/3)...[/dim]", end="\r")
            
    except Exception:
        pass
    finally:
        page.remove_listener("response", on_response)
        
    console.print(f"\n  [bold cyan][-][/bold cyan] Đã tìm thấy [bold]{len(seen_in_page)}[/bold] tài khoản. Đang vào từng profile để bóc SĐT...")
    for uname in seen_in_page:
        if db_manager.exists(uname):
            continue
        await fetch_profile(page, uname)

async def tiktok_inbox_worker(context):
    console.print("\n[bold magenta][Tiktok Inbox Bot] Đã kích hoạt chạy nền (Khoảng 1 tiếng gửi 1 tin).[/bold magenta]")
    while True:
        delay = random.uniform(55 * 60, 65 * 60)
        await asyncio.sleep(delay)
        lead = db_manager.get_pending_tiktok_msg()
        if not lead: continue
        username, name = lead
        try:
            page = await context.new_page()
            await page.goto(f"https://www.tiktok.com/@{username}", wait_until="domcontentloaded", timeout=45000)
            await asyncio.sleep(3)
            msg_btn = page.locator('div[data-testid="tux-web-text"]:text("Message")').first
            if await msg_btn.is_visible(timeout=10000):
                await msg_btn.click()
                await asyncio.sleep(5)
                chat_input = await page.wait_for_selector('div[contenteditable="true"], textarea, [data-e2e="chat-input"], .public-DraftEditor-content', state='visible', timeout=15000)
                msg = config.get_random_message(name)
                # Sử dụng fill để nhập toàn bộ nội dung một lúc, đảm bảo các dòng không bị tách thành nhiều tin nhắn
                await chat_input.fill(msg)
                await asyncio.sleep(2)
                await page.keyboard.press("Enter")
                db_manager.update_tiktok_msg_status(username, 'sent')
            else:
                db_manager.update_tiktok_msg_status(username, 'failed')
        except:
            db_manager.update_tiktok_msg_status(username, 'failed')
        finally:
            await page.close()

async def simulate_human_browsing(page):
    console.print("\n[bold yellow][~][/bold yellow] Đang mô phỏng tương tác người thật (xem feed & thả tim)...")
    try:
        await page.goto("https://www.tiktok.com", wait_until="domcontentloaded")
        await asyncio.sleep(3)
        
        num_videos = random.randint(3, 5)
        for i in range(num_videos):
            watch_time = random.randint(5, 10)
            console.print(f"  [dim]- Đang xem video {i+1}/{num_videos} trong {watch_time}s...[/dim]")
            await asyncio.sleep(watch_time)
            
            # 50% cơ hội thả tim (Like)
            if random.random() < 0.5:
                try:
                    like_btn = page.locator('[data-e2e="browse-like-icon"]').first
                    if await like_btn.is_visible(timeout=2000):
                        await like_btn.click()
                        console.print("    [dim][♥] Đã thả tim video![/dim]")
                except:
                    pass
            
            # Cuộn xuống video tiếp theo
            await page.keyboard.press("ArrowDown")
            await asyncio.sleep(random.uniform(1, 2))
            
    except Exception as e:
        console.print(f"  [dim]- Lỗi khi tương tác feed: {e}[/dim]")

async def run_crawler():
    console.print(Panel.fit("[bold cyan]TIKTOK CRAWLER - CHỈ MỤC TOP[/bold cyan]", border_style="cyan"))
    async with async_playwright() as p:
        user_data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiktok_profile")
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--disable-notifications"],
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.tiktok.com")
        
        try:
            await page.wait_for_selector('[data-e2e="profile-icon"]', timeout=5000)
            console.print("[bold green][✓] Đã nhận diện phiên đăng nhập TikTok.[/bold green]")
        except:
            console.print("\n[bold red][!] VUI LÒNG ĐĂNG NHẬP TRONG 60S...[/bold red]")
            await asyncio.sleep(60)
        
        import time
        start_time = time.time()
        asyncio.create_task(tiktok_inbox_worker(context))
        
        while True:
            for batch_name, keywords in KEYWORD_BATCHES.items():
                batch_keywords = list(keywords)
                random.shuffle(batch_keywords)
                for kw in batch_keywords:
                    if time.time() - start_time > 5 * 3600:
                        await asyncio.sleep(20 * 60)
                        start_time = time.time()
                    safe_kw = kw.replace(' ', '+')
                    # CHỈ QUÉT TAB TOP
                    await search_keyword(page, f"https://www.tiktok.com/search?q={safe_kw}", f"{kw} (Mục TOP)")
                    
                    # MÔ PHỎNG TƯƠNG TÁC NGƯỜI THẬT SAU MỖI TỪ KHÓA
                    await simulate_human_browsing(page)
                    
                    delay_mins = random.uniform(5, 7)
                    console.print(f"\n[bold magenta]Nghỉ {delay_mins:.1f} phút trước khi quét từ khóa tiếp theo...[/bold magenta]")
                    await asyncio.sleep(delay_mins * 60)

if __name__ == "__main__":
    asyncio.run(run_crawler())
