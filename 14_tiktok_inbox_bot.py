import asyncio
import random
import sys
import io
import time
from playwright.async_api import async_playwright
from rich.console import Console
from rich.panel import Panel

import os
import shutil

console = Console()
import db_manager
import config

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

async def run_inbox_bot():
    # Chọn dự án chạy
    project = "ciloa"
    for arg in sys.argv:
        if arg.lower() in ["ciloa", "bot_giat"]:
            project = arg.lower()
            console.print(f"[bold green][✓] Chạy dự án: {project.upper()}[/bold green]")
            break
    else:
        console.print("\n👉 CHỌN DỰ ÁN ĐỂ CHẠY TIKTOK INBOX BOT:")
        console.print("   [1] CILOA Watch (Đồng hồ)")
        console.print("   [2] Bột Giặt HARBJOEN")
        choice = input("👉 Nhập số 1 hoặc 2 (Mặc định là 1): ").strip()
        if choice == "2":
            project = "bot_giat"
        else:
            project = "ciloa"

    config.ACTIVE_PROJECT = project
    db_manager.init_db()
    
    project_display = "Bột Giặt HARBJOEN" if project == "bot_giat" else "CILOA Watch"
    console.print(Panel.fit(f"[bold magenta]KHOI DONG TIKTOK INBOX BOT 24/7 - DỰ ÁN: {project_display.upper()}[/bold magenta]\n[white]Hệ thống gửi tin nhắn tiếp cận KOC tự động...[/white]", border_style="magenta"))
    
    # TỰ ĐỘNG ĐỒNG BỘ PHIÊN ĐĂNG NHẬP TỪ CRAWLER SANG INBOX BOT
    if not os.path.exists(config.TIKTOK_INBOX_PROFILE_PATH) or not os.listdir(config.TIKTOK_INBOX_PROFILE_PATH):
        if os.path.exists(config.TIKTOK_PROFILE_PATH):
            console.print("[bold yellow][!] Phát hiện profile mới. Đang đồng bộ phiên đăng nhập từ Crawler sang...[/bold yellow]")
            try:
                shutil.copytree(config.TIKTOK_PROFILE_PATH, config.TIKTOK_INBOX_PROFILE_PATH, dirs_exist_ok=True)
                console.print("[bold green][✓] Đồng bộ phiên đăng nhập thành công! Không cần quét QR lại.[/bold green]")
            except Exception as e:
                console.print(f"[dim][!] Ghi chú đồng bộ profile: {e} (Tiếp tục khởi chạy...)[/dim]")
    
    # Tự động nhận diện tham số --headed để hiện trình duyệt đăng nhập khi cần
    is_headless = True
    if "--headed" in sys.argv:
        is_headless = False
        console.print("[bold yellow][!] ĐANG KHỞI CHẠY Ở CHẾ ĐỘ HIỆN MÀN HÌNH ĐỂ ĐĂNG NHẬP...[/bold yellow]")

    async with async_playwright() as p:
        user_data_dir = config.TIKTOK_INBOX_PROFILE_PATH
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=is_headless,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--disable-notifications"],
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()
        
        await page.goto("https://www.tiktok.com")
        
        # Kiểm tra trạng thái đăng nhập
        try:
            await page.wait_for_selector('[data-e2e="profile-icon"]', timeout=5000)
            console.print("[bold green][✓] Đã nhận diện phiên đăng nhập TikTok từ trước.[/bold green]")
        except:
            console.print("\n[bold red][!] CHƯA ĐĂNG NHẬP HOẶC PHIÊN HẾT HẠN.[/bold red]")
            console.print("    -> Bạn có 60 giây để quét mã QR hoặc đăng nhập tài khoản gửi tin nhắn ngay bây giờ...")
            await asyncio.sleep(60)
            
        while True:
            # Lấy 1 KOC đang chờ nhắn tin
            lead = db_manager.get_pending_tiktok_msg()
            if not lead:
                console.print("[dim]Không còn KOC nào chờ gửi tin nhắn TikTok. Đợi 5 phút quét lại...[/dim]")
                await asyncio.sleep(5 * 60)
                continue
                
            username, name = lead
            console.print(f"\n[cyan][Tiktok Inbox Bot] Mở profile @{username}...[/cyan]")
            
            try:
                # Mở tab mới để gửi tin nhắn
                msg_page = await context.new_page()
                await msg_page.goto(f"https://www.tiktok.com/@{username}", wait_until="domcontentloaded", timeout=45000)
                await asyncio.sleep(3)
                
                # Giả lập người thật: cuộn xem profile trước khi nhắn tin
                console.print(f"  [dim]Đang lướt xem profile của @{username}...[/dim]")
                for _ in range(random.randint(2, 4)):
                    scroll_amount = random.randint(300, 600)
                    await msg_page.mouse.wheel(0, scroll_amount)
                    await asyncio.sleep(random.uniform(1, 2))
                
                console.print(f"  [dim]Tìm nút Nhắn tin (Message)...[/dim]")
                await asyncio.sleep(3)
                
                # Tìm nút Message
                msg_btn = msg_page.locator('div[data-testid="tux-web-text"]:text("Message")').first
                
                if await msg_btn.is_visible(timeout=10000):
                    await msg_btn.click()
                    console.print(f"  [dim]Đang mở hộp thoại chat...[/dim]")
                    await asyncio.sleep(5)
                    
                    try:
                        chat_input = await msg_page.wait_for_selector('div[contenteditable="true"], textarea, [data-e2e="chat-input"], .public-DraftEditor-content', state='visible', timeout=15000)
                        
                        msg = config.get_random_message(name)
                        # Điền tin nhắn
                        await chat_input.fill(msg)
                        await asyncio.sleep(2)
                        await msg_page.keyboard.press("Enter")
                        
                        send_btn = msg_page.locator('[data-e2e="chat-send-button"], button[aria-label="Send"], button[aria-label="Gửi"]').first
                        if await send_btn.is_visible(timeout=2000):
                            await send_btn.click()
                            
                        console.print(f"  [dim]Đã gửi, đang kiểm tra trạng thái...[/dim]")
                        await asyncio.sleep(3)
                        
                        # Kiểm tra xem có bị TikTok báo "Too fast" chặn không
                        page_content = await msg_page.content()
                        if "Too fast" in page_content or "Gửi quá nhanh" in page_content or "couldn't send" in page_content.lower():
                            console.print(f"  [bold red][!][Tiktok Inbox Bot] Bị TikTok chặn: Too Fast[/bold red]")
                            db_manager.update_tiktok_msg_status(username, 'failed')
                            # Nếu bị chặn, nghỉ thêm lâu hơn cho an toàn
                            console.print(f"  [yellow]Nghỉ thêm 20 phút để tránh bị khóa tài khoản...[/yellow]")
                            await asyncio.sleep(20 * 60)
                        else:
                            console.print(f"  [bold green][✓] Đã inbox thành công cho @{username}[/bold green]")
                            db_manager.update_tiktok_msg_status(username, 'sent')
                    except Exception as e:
                        console.print(f"  [dim][-]/[Tiktok Inbox Bot] Lỗi trong lúc gửi tin cho @{username}: {e}[/dim]")
                        db_manager.update_tiktok_msg_status(username, 'failed')
                else:
                    console.print(f"  [dim][-]/[Tiktok Inbox Bot] @{username} không mở nhắn tin cho người lạ.[/dim]")
                    db_manager.update_tiktok_msg_status(username, 'failed')
                    
            except Exception as e:
                console.print(f"  [dim][-]/[Tiktok Inbox Bot] Lỗi khi xử lý @{username}: {e}[/dim]")
                db_manager.update_tiktok_msg_status(username, 'failed')
            finally:
                try:
                    await msg_page.close()
                except:
                    pass
            
            # Nghỉ ngơi giữa các lần gửi tin (55 đến 65 phút để chống spam tuyệt đối)
            delay = random.uniform(55 * 60, 65 * 60)
            console.print(f"\n[dim]Nghỉ ngơi {int(delay/60)} phút trước lượt nhắn tin tiếp theo để bảo vệ tài khoản...[/dim]")
            await asyncio.sleep(delay)

if __name__ == "__main__":
    asyncio.run(run_inbox_bot())
