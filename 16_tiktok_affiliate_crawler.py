import asyncio
import random
import sys
import io
import os
import sqlite3
import subprocess
import time
from playwright.async_api import async_playwright
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from metrics_utils import normalize_count_text, normalize_gmv_text
import config
import db_manager

console = Console()

# Đảm bảo hiển thị tiếng Việt chuẩn trên Windows CMD
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

DB_TEST_PATH = "koc_leads_test.db"
DB_MAIN_PATH = config.DB_PATH
TARGET_KOC_LIMIT = 20000  # GIỚI HẠN MỤC TIÊU DỪNG TOOL

def get_test_table():
    project = getattr(config, "ACTIVE_PROJECT", "ciloa")
    return "leads_test_harbjoen" if project == "bot_giat" else "leads_test_ciloa"


# Load từ khóa từ config để dễ quản lý tập trung
DEFAULT_KEYWORDS_CILOA = getattr(config, "DEFAULT_KEYWORDS_CILOA", [])
DEFAULT_KEYWORDS_BOT_GIAT = getattr(config, "DEFAULT_KEYWORDS_BOT_GIAT", [])

def init_test_db():
    """Khởi tạo cơ sở dữ liệu thử nghiệm độc lập"""
    conn = sqlite3.connect(DB_TEST_PATH)
    c = conn.cursor()
    
    # Tự động rename bảng test cũ nếu có
    rename_test_tables = [
        ("leads_test", "leads_test_ciloa"),
        ("leads_test_bot_giat", "leads_test_harbjoen")
    ]
    for old_name, new_name in rename_test_tables:
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (old_name,))
        old_exists = c.fetchone()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (new_name,))
        new_exists = c.fetchone()
        if old_exists and not new_exists:
            try:
                c.execute(f"ALTER TABLE {old_name} RENAME TO {new_name}")
                print(f"[OK] Renamed test table: {old_name} -> {new_name}")
            except Exception:
                pass

    table = get_test_table()
    c.execute(f'''
        CREATE TABLE IF NOT EXISTS {table} (
            username TEXT PRIMARY KEY,
            display_name TEXT,
            gmv TEXT,
            products_sold TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def clean_test_db_against_main_db():
    """Dọn dẹp DB Test trước khi chạy: Xóa các KOC đã tồn tại trong DB Gốc"""
    if not os.path.exists(DB_MAIN_PATH) or not os.path.exists(DB_TEST_PATH):
        return
        
    try:
        conn_test = sqlite3.connect(DB_TEST_PATH)
        c_test = conn_test.cursor()
        
        conn_main = sqlite3.connect(DB_MAIN_PATH)
        c_main = conn_main.cursor()
        
        test_table = get_test_table()
        main_table = db_manager.get_leads_table()
        
        c_test.execute(f"SELECT username FROM {test_table}")
        test_users = [row[0] for row in c_test.fetchall()]
        
        duplicates_to_delete = []
        for user in test_users:
            try:
                c_main.execute(f"SELECT 1 FROM {main_table} WHERE username = ?", (user,))
                if c_main.fetchone():
                    duplicates_to_delete.append(user)
            except Exception:
                break
                
        if duplicates_to_delete:
            c_test.executemany(f"DELETE FROM {test_table} WHERE username = ?", [(u,) for u in duplicates_to_delete])
            conn_test.commit()
            console.print(f"[bold yellow][!] Hệ thống dọn dẹp: Đã xóa {len(duplicates_to_delete)} KOC trùng lặp khỏi DB Test do đã tồn tại trong DB Gốc.[/bold yellow]")
            
        conn_main.close()
        conn_test.close()
    except Exception as e:
        console.print(f"[red][!] Lỗi khi dọn dẹp DB Test: {e}[/red]")

def save_test_lead(username, display_name, gmv, products_sold):
    """Lưu hoặc cập nhật thông tin KOC vào DB test"""
    normalized_gmv = normalize_gmv_text(gmv)
    normalized_products_sold = normalize_count_text(products_sold)
    conn = sqlite3.connect(DB_TEST_PATH)
    c = conn.cursor()
    table = get_test_table()
    try:
        c.execute(f'''
            INSERT INTO {table} (username, display_name, gmv, products_sold)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                display_name = excluded.display_name,
                gmv = excluded.gmv,
                products_sold = excluded.products_sold
        ''', (username, display_name, normalized_gmv, normalized_products_sold))
        conn.commit()
        return True
    except Exception as e:
        console.print(f"[red][!] Lỗi ghi DB: {e}[/red]")
        return False
    finally:
        conn.close()

def check_exists_in_main_db(username):
    """Kiểm tra xem KOC đã tồn tại trong DB gốc (koc_leads.db) hay chưa"""
    if not os.path.exists(DB_MAIN_PATH):
        return False
        
    conn = sqlite3.connect(DB_MAIN_PATH)
    c = conn.cursor()
    table = db_manager.get_leads_table()
    try:
        c.execute(f"SELECT 1 FROM {table} WHERE username = ?", (username,))
        result = c.fetchone()
        return result is not None
    except Exception:
        return False
    finally:
        conn.close()

def update_main_lead_affiliate_metrics(username, gmv, products_sold):
    """Cập nhật GMV và số sản phẩm bán cho KOC đã tồn tại trong DB gốc"""
    if not os.path.exists(DB_MAIN_PATH):
        return False

    normalized_gmv = normalize_gmv_text(gmv)
    normalized_products_sold = normalize_count_text(products_sold)
    conn = sqlite3.connect(DB_MAIN_PATH)
    c = conn.cursor()
    table = db_manager.get_leads_table()
    try:
        c.execute(
            f"""
            UPDATE {table}
            SET gmv = ?, products_sold = ?
            WHERE username = ?
            """,
            (normalized_gmv, normalized_products_sold, username),
        )
        conn.commit()
        return c.rowcount > 0
    except Exception as e:
        console.print(f"[red][!] Lỗi cập nhật GMV/Product Sold DB Gốc cho @{username}: {e}[/red]")
        return False
    finally:
        conn.close()

def get_collected_count():
    """Lấy số lượng KOC đã cào được trong DB test"""
    conn = sqlite3.connect(DB_TEST_PATH)
    c = conn.cursor()
    table = get_test_table()
    c.execute(f"SELECT COUNT(*) FROM {table}")
    count = c.fetchone()[0]
    conn.close()
    return count

def get_chrome_path():
    """Tìm đường dẫn ứng dụng Google Chrome thật trên Windows"""
    possible_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe")
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None

async def run_affiliate_crawler():
    # Bước 0: Chọn dự án chạy
    project = "ciloa"
    if len(sys.argv) > 1 and sys.argv[1].lower() in ["ciloa", "bot_giat"]:
        project = sys.argv[1].lower()
        console.print(f"[bold green][✓] Dự án chạy tự động từ đối số: {project.upper()}[/bold green]")
    else:
        console.print("\n[bold yellow]👉 CHỌN DỰ ÁN ĐỂ CHẠY CRAWLER KOC:[/bold yellow]")
        console.print("   [1] CILOA Watch (Đồng hồ)")
        console.print("   [2] Bột Giặt HARBJOEN")
        choice = input("👉 Nhập số 1 hoặc 2 (Mặc định là 1): ").strip()
        if choice == "2":
            project = "bot_giat"
        else:
            project = "ciloa"

    config.ACTIVE_PROJECT = project
    db_manager.init_db()  # Đảm bảo DB được khởi tạo bảng và di chuyển nếu có
    
    # Khởi tạo DB test
    init_test_db()
    
    # Dọn dẹp DB test: Loại bỏ các bản ghi trùng lặp với DB gốc trước khi chạy
    clean_test_db_against_main_db()
    
    if project == "bot_giat":
        default_keywords_set = DEFAULT_KEYWORDS_BOT_GIAT
        project_name = "Bột Giặt HARBJOEN"
    else:
        default_keywords_set = DEFAULT_KEYWORDS_CILOA
        project_name = "CILOA Watch (Đồng hồ)"
        
    console.print(Panel.fit(
        f"[bold green]CRAWLER KOC AFFILIATE - DỰ ÁN: {project_name.upper()}[/bold green]\n"
        "[yellow]► Giới hạn dừng: TỰ ĐỘNG DỪNG HOÀN TOÀN KHI THU THẬP ĐỦ 20000 KOC.\n"
        "► Giãn cách từ khóa: Nghỉ ngẫu nhiên từ 10 đến 15 PHÚT trước khi đổi từ khóa mới.\n"
        "► Giãn cách cuộn: Nghỉ ngẫu nhiên từ 5 đến 10 GIÂY sau mỗi lần cuộn trang.\n"
        "► Giới hạn cuộn: Đúng tối đa 50 lần cuộn cho mỗi từ khóa.\n"
        f"► Chống trùng lặp: Tự động gom dữ liệu sạch sẽ vào {DB_TEST_PATH}.[/yellow]"
    ))
    
    # Bước 1: Cho phép người dùng chọn danh sách từ khóa mặc định hoặc nhập mới
    console.print("\n[bold yellow]⌨️  CẤU HÌNH TỪ KHÓA TÌM KIẾM KOC:[/bold yellow]")
    console.print(f"[cyan]Đã cài sẵn danh sách [bold green]{len(default_keywords_set)} từ khóa[/bold green] ({project_name}).[/cyan]")
    keywords_input = input("👉 Nhấn ENTER để chạy ngay danh sách mặc định này,\n   (Hoặc tự nhập các từ khóa mới cách nhau bằng dấu phẩy): ")
    
    if not keywords_input.strip():
        keywords = default_keywords_set
    else:
        keywords = [k.strip() for k in keywords_input.split(",") if k.strip()]
        
    console.print(f"[bold green][✓] Sẵn sàng chạy với danh sách {len(keywords)} từ khóa.[/bold green]")
    
    chrome_path = get_chrome_path()
    if not chrome_path:
        console.print("[bold red][!] LỖI: Không tìm thấy ứng dụng Google Chrome trên máy tính![/bold red]")
        return
        
    landing_url = "https://seller.tiktokshopglobalselling.com/affiliate/landing?shop_region=VN"
    profile_path = os.path.abspath("./tiktok_affiliate_profile")
    
    # Khởi chạy Chrome thật dưới dạng tiến trình độc lập với cổng debug 9222
    console.print(f"[cyan][▸] Khởi động trình duyệt Google Chrome thật...[/cyan]")
    try:
        subprocess.Popen([
            chrome_path,
            "--remote-debugging-port=9222",
            f"--user-data-dir={profile_path}",
            "--start-maximized",
            "--no-first-run",
            "--no-default-browser-check"
        ])
    except Exception as e:
        console.print(f"[bold red][!] Không thể mở Chrome thật: {e}[/bold red]")
        return
        
    await asyncio.sleep(4) # Đợi Chrome khởi động hẳn
    
    async with async_playwright() as p:
        console.print("[cyan][▸] Kết nối Playwright vào trình duyệt Chrome thật đang chạy...[/cyan]")
        try:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        except Exception as e:
            console.print(f"[bold red][!] Lỗi kết nối cổng 9222: {e}[/bold red]")
            return
            
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else await context.new_page()
        
        console.print(f"[cyan][▸] Đang mở trang Portal: {landing_url}[/cyan]")
        await page.goto(landing_url)
        
        # --- BƯỚC THAO TÁC CỦA NGƯỜI DÙNG ---
        console.print("\n[bold yellow]============================================================[/bold yellow]")
        console.print("[bold yellow]👉 HƯỚNG DẪN THAO TÁC BẰNG TAY TRÊN TRÌNH DUYỆT CHROME:[/bold yellow]")
        console.print("[white] 1. Tiến hành đăng nhập tài khoản Shop của bạn.[/white]")
        console.print("[white] 2. Đi tới hoặc mở Tab có đường dẫn KOC của bạn:[/white]")
        console.print("[cyan]    https://affiliate.tiktok.com/connection/creator?shop_region=VN&shop_id=7494361676234327583[/cyan]")
        console.print("[bold yellow]► SAU KHI ĐÃ NHÌN THẤY TRANG 'TÌM NHÀ SÁNG TẠO' TRÊN MÀN HÌNH CHROME THẬT...[/bold yellow]")
        console.print("[bold yellow]============================================================[/bold yellow]\n")
        
        # Chờ người dùng nhấn Enter/gõ ok trên CMD
        await asyncio.to_thread(input, "⌨️  Sau khi chuẩn bị xong, gõ 'ok' (hoặc nhấn Enter) tại đây để bắt đầu chạy: ")
        
        console.print("\n[bold green][✓] Đang quét tất cả các Tab trình duyệt để kết nối với đúng Tab danh sách KOC...[/bold green]")
        
        # ƯU TIÊN KẾT NỐI VỚI ĐÚNG TAB CÓ LINK KOC CỦA BẠN
        all_pages = context.pages
        active_page = page
        
        target_link_snippet = "7494361676234327583"
        found_exact_tab = False
        
        for p_tab in all_pages:
            try:
                url = p_tab.url
                if target_link_snippet in url:
                    active_page = p_tab
                    found_exact_tab = True
                    console.print(f"[bold green][✓] Đã khớp chính xác tuyệt đối với Tab KOC Affiliate của bạn: [white]{url}[/white][/bold green]")
                    break
            except:
                pass
                
        if not found_exact_tab:
            for p_tab in all_pages:
                try:
                    url = p_tab.url
                    if "affiliate.tiktok.com" in url or "connection/creator" in url or "creator-search" in url or "affiliate/connection" in url:
                        active_page = p_tab
                        found_exact_tab = True
                        console.print(f"[bold green][✓] Đã kết nối với Tab danh sách KOC: [white]{url}[/white][/bold green]")
                        break
                except:
                    pass
                    
        if not found_exact_tab and len(all_pages) > 0:
            active_page = all_pages[-1]
            console.out(f"[yellow][!] Kết nối với Tab mới nhất: [white]{active_page.url}[/white][/yellow]")
        
        # --- TRỘN NGẪU NHIÊN TỪ KHÓA TRƯỚC KHI CHẠY ---
        # Xáo trộn thứ tự từ khóa ngẫu nhiên mỗi lần chạy để tránh tạo ra quy luật (Pattern) bị TikTok phát hiện
        random.shuffle(keywords)
        console.print(f"\n[cyan][▸] Đã xáo trộn ngẫu nhiên thứ tự {len(keywords)} từ khóa mục tiêu để bảo mật thao tác.[/cyan]")
        
        # --- VÒNG LẶP DUYỆT TỪNG TỪ KHÓA ---
        for kw_idx, keyword in enumerate(keywords, 1):
            
            # --- KIỂM TRA GIỚI HẠN 20000 KOC TRƯỚC KHI CHẠY TỪ KHÓA MỚI ---
            if get_collected_count() >= TARGET_KOC_LIMIT:
                console.print(Panel.fit(
                    f"[bold green]🎉 ĐẠT MỤC TIÊU HOÀN THÀNH: {TARGET_KOC_LIMIT} KOC![/bold green]\n"
                    f"[yellow]► Hiện tại trong Database đã có: [bold white]{get_collected_count()} KOC[/bold white].\n"
                    f"► Hệ thống tự động dừng và lưu trữ dữ liệu an toàn.[/yellow]"
                ))
                break
            
            # --- CƠ CHẾ NGHỈ GIỮA HAI TỪ KHÓA (10 - 15 PHÚT) ---
            if kw_idx > 1:
                sleep_minutes = random.randint(10, 15)
                sleep_seconds = sleep_minutes * 60
                console.print(Panel.fit(
                    f"[bold yellow]⏳ CHẾ ĐỘ CHỜ CHỐNG ANTIBOT KÍCH HOẠT...[/bold yellow]\n"
                    f"[cyan]Bot sẽ nghỉ ngẫu nhiên [bold green]{sleep_minutes} phút[/bold green] trước khi đổi sang từ khóa tiếp theo.\n"
                    f"Điều này giúp tài khoản của bạn hoàn toàn an toàn trước các thuật toán phát hiện tự động của TikTok.[/cyan]"
                ))
                
                # Countdown hiển thị tiến trình mỗi 30 giây để người dùng dễ theo dõi
                for remaining in range(sleep_seconds, 0, -30):
                    # Kiểm tra ngắt sớm nếu có hành động tắt
                    mins_rem = remaining // 60
                    secs_rem = remaining % 60
                    console.print(f"  [⏳] Thời gian nghỉ còn lại: {mins_rem} phút {secs_rem} giây...")
                    await asyncio.sleep(30)
            
            console.print(Panel.fit(
                f"[bold green]🔥 [TỪ KHÓA {kw_idx}/{len(keywords)}]: ĐANG TIẾN HÀNH TÌM KIẾM TỪ KHÓA: '{keyword}'[/bold green]\n"
                f"[yellow]► Giới hạn: Cuộn tối đa 50 lần.\n"
                f"► Tốc độ: Cuộn chậm ngẫu nhiên 5-10s để chống bị khóa.[/yellow]"
            ))
            
            # Cuộn lên đầu trang trước khi tìm ô nhập liệu để đảm bảo phần tử hiển thị rõ ràng
            console.print("  [▸] Cuộn lên đầu trang để sẵn sàng tìm kiếm...")
            await active_page.evaluate('window.scrollTo({ top: 0, behavior: "smooth" })')
            await asyncio.sleep(1.5)
            
            # Tự động tìm kiếm ô nhập từ khóa trên trang TikTok
            # Sử dụng data-tid chuẩn của hệ thống ByteDance và dùng .first để tránh lỗi Strict Mode của Playwright
            search_selectors = [
                'input[data-tid="m4b_input_search"]',
                'input[placeholder*="Tìm kiếm tên"]',
                'input[placeholder*="Tìm kiếm"]',
                'input[placeholder*="Search"]',
                'input.arco-input[type="text"]'
            ]
            
            active_selector = None
            for sel in search_selectors:
                try:
                    if await active_page.locator(sel).first.is_visible(timeout=1500):
                        active_selector = sel
                        break
                except:
                    pass
            
            if active_selector:
                console.print(f"[cyan][▸] Đang tự động điền từ khóa: '{keyword}'...[/cyan]")
                try:
                    # Click và làm sạch ô tìm kiếm
                    await active_page.locator(active_selector).first.click()
                    await active_page.locator(active_selector).first.fill("")
                    
                    # Giả lập gõ phím từ khóa giống người thật
                    await active_page.locator(active_selector).first.press_sequentially(keyword, delay=80)
                    await active_page.locator(active_selector).first.press("Enter")
                    
                    console.print("[cyan][▸] Đang đợi trang tải dữ liệu KOC mới trong 5 giây...[/cyan]")
                    await asyncio.sleep(5)
                except Exception as e:
                    console.print(f"[red][!] Lỗi khi tự động điền từ khóa: {e}[/red]")
                    console.print("[yellow][!] Vui lòng tự gõ từ khóa và ấn Tìm kiếm bằng tay trên Chrome nếu Bot bị kẹt.[/yellow]")
                    await asyncio.to_thread(input, "Ấn Enter tại đây sau khi bạn đã tìm kiếm bằng tay để Bot tiếp tục cào...")
            else:
                console.print("[red][!] LỖI: Không tìm thấy ô nhập từ khóa tìm kiếm trên màn hình![/red]")
                console.print("[yellow]Vui lòng tự gõ từ khóa vào ô tìm kiếm trên Chrome rồi ấn Tìm kiếm.[/yellow]")
                await asyncio.to_thread(input, "Ấn Enter tại đây sau khi bạn đã tìm kiếm bằng tay để Bot tiếp tục cào...")
            
            # Khởi tạo quá trình cào cho từ khóa hiện tại
            scraped_set = set()
            no_new_data_counter = 0
            max_scrolls = 50  # GIỚI HẠN CHUẨN 50 LẦN CUỘN
            
            for round_num in range(1, max_scrolls + 1):
                
                # --- KIỂM TRA GIỚI HẠN TRONG LÚC CUỘN ---
                if get_collected_count() >= TARGET_KOC_LIMIT:
                    break
                
                console.print(f"\n[bold cyan]─── Từ khóa '{keyword}' | Lượt quét & Cuộn #{round_num}/{max_scrolls} ───[/bold cyan]")
                
                # Trích xuất dữ liệu cột-by-cột của bảng Arco-Table
                extracted_data = await active_page.evaluate('''() => {
                    const results = [];
                    let rows = Array.from(document.querySelectorAll('tr, .arco-table-tr'));
                    
                    if (rows.length === 0) {
                        rows = Array.from(document.querySelectorAll('div')).filter(el => {
                            return el.children.length > 0 && el.textContent.includes('Mời') && el.textContent.length < 600;
                        });
                    }
                    
                    rows.forEach(row => {
                        const tdList = Array.from(row.querySelectorAll('td, .arco-table-td'));
                        if (tdList.length < 5) return;
                        
                        const creatorText = (tdList[1].innerText || tdList[1].textContent || '').trim();
                        const creatorParts = creatorText.split('\\n').map(p => p.trim()).filter(p => p.length > 0);
                        if (creatorParts.length === 0) return;
                        
                        const username = creatorParts[0];
                        if (!/^[a-zA-Z0-9._]{3,30}$/.test(username)) return;
                        
                        const skipWords = ['video', 'chat', 'home', 'search', 'login', 'VN', 'EN', 'GMV', 'Mời', 'Nhà sáng tạo'];
                        if (skipWords.includes(username)) return;
                        
                        let display_name = creatorParts[1] || username;
                        
                        // Cấu trúc cột 3 là GMV, cột 4 là Số món bán
                        let gmv = (tdList[3].innerText || tdList[3].textContent || 'N/A').trim().replace(/\\n/g, ' ');
                        let products_sold = (tdList[4].innerText || tdList[4].textContent || 'N/A').trim().replace(/\\n/g, ' ');
                        
                        results.push({
                            username: username,
                            display_name: display_name,
                            gmv: gmv,
                            products_sold: products_sold
                        });
                    });
                    
                    return results;
                }''')
                
                new_leads_in_round = 0
                
                if extracted_data:
                    table = Table(title=f"Dữ liệu cào từ khóa '{keyword}' | Lượt #{round_num}")
                    table.add_column("Username (ID)", style="cyan")
                    table.add_column("Tên KOC", style="magenta")
                    table.add_column("GMV", style="green")
                    table.add_column("Sản phẩm đã bán", style="yellow")
                    table.add_column("Trạng thái lọc trùng", style="bold white")
                    
                    for koc in extracted_data:
                        username = koc["username"]
                        display_name = koc["display_name"]
                        gmv = koc["gmv"]
                        products_sold = koc["products_sold"]
                        
                        # --- KIỂM TRA LỌC TRÙNG VỚI DB GỐC ---
                        if check_exists_in_main_db(username):
                            if update_main_lead_affiliate_metrics(username, gmv, products_sold):
                                table.add_row(username, display_name, gmv, products_sold, "[yellow]Đã có - cập nhật GMV/Sold[/yellow]")
                            else:
                                table.add_row(username, display_name, gmv, products_sold, "[red]Đã có - lỗi cập nhật[/red]")
                        else:
                            table.add_row(username, display_name, gmv, products_sold, "[green]MỚI[/green]")
                            
                            # CHỈ lưu vào DB Test những KOC MỚI hoàn toàn (chưa từng cào trước đây)
                            is_new = save_test_lead(username, display_name, gmv, products_sold)
                            if is_new and username not in scraped_set:
                                scraped_set.add(username)
                                new_leads_in_round += 1
                    
                    console.print(table)
                else:
                    console.print("[yellow][!] Lượt này chưa đọc được phần tử KOC nào. Đang thử cuộn thêm...[/yellow]")
                
                if new_leads_in_round > 0:
                    no_new_data_counter = 0
                    console.print(f"[bold green][✓] Cào thêm được +{new_leads_in_round} KOC mới trong lượt này![/bold green]")
                else:
                    no_new_data_counter += 1
                    console.print(f"[yellow][!] Không có KOC mới ({no_new_data_counter}/8 lượt không có dữ liệu mới)[/yellow]")
                
                # Nếu đã cuộn liên tiếp 8 lần không có bất kỳ KOC mới nào, dừng sớm từ khóa này để chuyển sang từ khóa tiếp theo
                if no_new_data_counter >= 8:
                    console.print(f"[bold yellow][!] Đã cuộn 8 lần liên tục không có thêm KOC mới. Kết thúc sớm từ khóa '{keyword}' để sang từ khóa tiếp theo.[/bold yellow]")
                    break
                
                # Kích hoạt siêu cuộn (Ultra-Scroll) - GIẢ LẬP CUỘN CHUỘT NGƯỜI THẬT
                if round_num < max_scrolls:
                    console.print("  [▸] Đang thực hiện kéo xuống cuối trang...")
                    
                    # Cuộn trực tiếp xuống cuối các phần tử cuộn được và cuối trang
                    await active_page.evaluate('''() => {
                        const scrollableElements = Array.from(document.querySelectorAll('div, tbody, ul, section')).filter(el => {
                            const style = window.getComputedStyle(el);
                            return (
                                style.overflowY === 'auto' || 
                                style.overflowY === 'scroll' || 
                                el.scrollHeight > el.clientHeight
                            );
                        });
                        scrollableElements.forEach(el => {
                            el.scrollTop = el.scrollHeight;
                        });
                        window.scrollTo(0, document.body.scrollHeight);
                    }''')
                    
                    # --- CƠ CHẾ NGHỈ NGẪU NHIÊN GIỮA MỖI LẦN CUỘN (5 - 10 GIÂY) ---
                    scroll_sleep = random.randint(5, 10)
                    console.print(f"  [⏳] Nghỉ ngẫu nhiên {scroll_sleep} giây chống phát hiện bot...")
                    await asyncio.sleep(scroll_sleep)
            
            # Kiểm tra thoát do đủ giới hạn sau vòng lặp từ khóa
            if get_collected_count() >= TARGET_KOC_LIMIT:
                console.print(Panel.fit(
                    f"[bold green]🎉 ĐẠT MỤC TIÊU HOÀN THÀNH: {TARGET_KOC_LIMIT} KOC![/bold green]\n"
                    f"[yellow]► Hiện tại trong Database đã có: [bold white]{get_collected_count()} KOC[/bold white].\n"
                    f"► Hệ thống tự động dừng và lưu trữ dữ liệu an toàn.[/yellow]"
                ))
                break
                
            console.print(f"[bold green]✓ Hoàn thành cào từ khóa '{keyword}'. Tổng KOC trong database: {get_collected_count()}[/bold green]\n")
            
        console.print("\n[bold green]🎉 HOÀN THÀNH TẤT CẢ TỪ KHÓA TÌM KIẾM HOẶC ĐẠT GIỚI HẠN MỤC TIÊU![/bold green]")
        console.print(f"[bold green]Đã thu thập và lưu thành công tổng số {get_collected_count()} KOC vào database: [white]{DB_TEST_PATH}[/white][/bold green]\n")
        
        console.print("[bold yellow][!] Cửa sổ Chrome sẽ được giữ lại để bạn kiểm tra. Nhấn Ctrl+C trên CMD để dừng hoàn toàn.[/bold yellow]")
        while True:
            await asyncio.sleep(3600)

if __name__ == "__main__":
    asyncio.run(run_affiliate_crawler())
