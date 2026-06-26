# -*- coding: utf-8 -*-
"""
ADMIN TOOLS - Bộ công cụ quản trị hệ thống CILOA
==================================================
Gộp các công cụ ít dùng vào 1 nơi cho gọn:
  [1]  Thống kê trạng thái Zalo (pending / sent / failed)
  [2]  Xuất Excel leads (LIVE hoặc tất cả)
  [3]  Xuất Excel leads thất bại Zalo
  [4]  Xuất Excel leads không có SĐT
  [5]  Xuất toàn bộ DB (leads + reminders)
  [6]  Rà soát SĐT mới từ Bio (xem + cập nhật DB)
  [7]  Xóa leads chất lượng thấp (GMV < 40M & Sold < 300)
  [0]  Thoát
"""

import io
import os
import sys
import sqlite3
import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

import config
import db_manager
import metrics_utils
from phone_utils import extract_phones

# ──────────────────────────────────────────────
# HELPER: chọn dự án
# ──────────────────────────────────────────────

def choose_project():
    print("\n👉 CHỌN DỰ ÁN:")
    print("   [1] CILOA Watch")
    print("   [2] Bột Giặt HARBJOEN")
    c = input("   Nhập số (Mặc định 1): ").strip()
    if c == "2":
        config.ACTIVE_PROJECT = "bot_giat"
    else:
        config.ACTIVE_PROJECT = "ciloa"
    db_manager.init_db()
    project_name = "Bột Giặt HARBJOEN" if config.ACTIVE_PROJECT == "bot_giat" else "CILOA Watch"
    print(f"   → Dự án: {project_name} | DB: {config.DB_PATH}\n")

def get_table():
    """Trả về tên bảng leads của dự án đang active."""
    return db_manager.get_leads_table()

def open_file(path: str):
    try:
        os.startfile(path)
    except Exception:
        pass


# ──────────────────────────────────────────────
# [1] THỐNG KÊ TRẠNG THÁI ZALO
# ──────────────────────────────────────────────

def tool_check_zalo_status():
    choose_project()
    table = get_table()
    conn = sqlite3.connect(config.DB_PATH)
    c = conn.cursor()

    c.execute(f"SELECT COUNT(*) FROM {table}")
    total = c.fetchone()[0]

    c.execute(f"SELECT COUNT(*) FROM {table} WHERE phone != '' AND phone IS NOT NULL")
    with_phone = c.fetchone()[0]

    c.execute(f"SELECT COUNT(*) FROM {table} WHERE phone != '' AND phone IS NOT NULL AND zalo_status = 'pending'")
    pending = c.fetchone()[0]

    c.execute(f"SELECT COUNT(*) FROM {table} WHERE phone != '' AND phone IS NOT NULL AND zalo_status = 'sent'")
    sent = c.fetchone()[0]

    c.execute(f"SELECT COUNT(*) FROM {table} WHERE phone != '' AND phone IS NOT NULL AND zalo_status = 'failed'")
    failed = c.fetchone()[0]

    c.execute(f"SELECT username, display_name, phone FROM {table} WHERE phone != '' AND phone IS NOT NULL AND zalo_status = 'pending' LIMIT 5")
    next_leads = c.fetchall()
    conn.close()

    avg_min = 26.0
    leads_per_hour = 60.0 / avg_min
    days_24h = pending / (leads_per_hour * 24.0) if pending > 0 else 0
    days_12h = pending / (leads_per_hour * 12.0) if pending > 0 else 0
    days_8h  = pending / (leads_per_hour * 8.0)  if pending > 0 else 0

    print("=" * 60)
    print("         HỆ THỐNG THỐNG KÊ CHIẾN DỊCH ZALO")
    print("=" * 60)
    print(f" 📊 Tổng số KOC đã thu thập:         {total} người")
    print(f" 📞 Số KOC có SĐT:                   {with_phone} người")
    print("-" * 60)
    print(f" ⏳ PENDING (chưa gửi):               {pending} người")
    print(f" ✅ Đã gửi thành công (sent):         {sent} người")
    print(f" ❌ Gửi thất bại (failed):            {failed} người")
    print("-" * 60)
    print(" 📅 DỰ KIẾN HOÀN THÀNH (tốc độ 26 phút/tin):")
    if pending > 0:
        print(f"   🚀 24/7:       ~{days_24h:.1f} ngày")
        print(f"   🕒 12h/ngày:   ~{days_12h:.1f} ngày")
        print(f"   💼 8h/ngày:    ~{days_8h:.1f} ngày")
    else:
        print("   🎉 Đã gửi xong toàn bộ!")
    print("=" * 60)

    if next_leads:
        print(" 🎯 5 KOC SẼ GỬI TIẾP THEO:")
        for i, (username, name, phone) in enumerate(next_leads, 1):
            print(f"   {i}. {name} (@{username}) | SĐT: {phone}")
    print("=" * 60)


# ──────────────────────────────────────────────
# [2] XUẤT EXCEL LEADS
# ──────────────────────────────────────────────

def tool_export_leads():
    choose_project()
    try:
        import pandas as pd
    except ImportError:
        print("[LỖI] Cần cài: pip install pandas openpyxl")
        return

    table = get_table()
    print("Chọn loại xuất:")
    print("  [1] Chỉ leads LIVE")
    print("  [2] Tất cả leads")
    c = input("  Nhập số (Mặc định 1): ").strip()
    export_all = (c == "2")

    query = f"SELECT * FROM {table}"
    if not export_all:
        query += " WHERE is_live = 'LIVE'"
    query += " ORDER BY created_at DESC"

    with sqlite3.connect(config.DB_PATH) as conn:
        df = pd.read_sql_query(query, conn)

    if df.empty:
        print("Không có dữ liệu.")
        return

    label = "All" if export_all else "LIVE"
    out = Path(config.BASE_DIR) / f"Export_Leads_{label}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(out, index=False)
    print(f"[✓] Xuất {len(df)} leads → {out}")
    open_file(str(out))


# ──────────────────────────────────────────────
# [3] XUẤT EXCEL LEADS THẤT BẠI ZALO
# ──────────────────────────────────────────────

def tool_export_failed_zalo():
    choose_project()
    try:
        import pandas as pd
    except ImportError:
        print("[LỖI] Cần cài: pip install pandas openpyxl")
        return

    table = get_table()
    query = f"SELECT username, display_name, phone, bio, profile_url FROM {table} WHERE zalo_status = 'failed'"

    with sqlite3.connect(config.DB_PATH) as conn:
        df = pd.read_sql_query(query, conn)

    if df.empty:
        print("Không có lead thất bại Zalo.")
        return

    out = Path(config.BASE_DIR) / f"Export_Zalo_Failed_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(out, index=False)
    print(f"[✓] Xuất {len(df)} leads thất bại → {out}")
    open_file(str(out))


# ──────────────────────────────────────────────
# [4] XUẤT EXCEL LEADS KHÔNG CÓ SĐT
# ──────────────────────────────────────────────

def tool_export_no_phone():
    choose_project()
    try:
        import pandas as pd
    except ImportError:
        print("[LỖI] Cần cài: pip install pandas openpyxl")
        return

    table = get_table()
    query = f"SELECT username, display_name, followers, bio, profile_url FROM {table} WHERE phone IS NULL OR phone = ''"

    with sqlite3.connect(config.DB_PATH) as conn:
        df = pd.read_sql_query(query, conn)

    if df.empty:
        print("Tất cả leads đều đã có SĐT!")
        return

    out = Path(config.BASE_DIR) / f"Export_No_Phone_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(out, index=False)
    print(f"[✓] Xuất {len(df)} leads không SĐT → {out}")
    open_file(str(out))


# ──────────────────────────────────────────────
# [5] XUẤT TOÀN BỘ DB (leads + reminders)
# ──────────────────────────────────────────────

def tool_export_full_db():
    choose_project()
    try:
        import pandas as pd
    except ImportError:
        print("[LỖI] Cần cài: pip install pandas openpyxl")
        return

    table = get_table()
    out = Path(config.BASE_DIR) / f"Export_Full_DB_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    with sqlite3.connect(config.DB_PATH) as conn:
        df_leads = pd.read_sql_query(f"SELECT * FROM {table}", conn)
        try:
            df_reminders = pd.read_sql_query("SELECT * FROM zalo_reminders", conn)
        except Exception:
            df_reminders = None

        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            df_leads.to_excel(writer, sheet_name="Leads", index=False)
            if df_reminders is not None and not df_reminders.empty:
                df_reminders.to_excel(writer, sheet_name="Reminders", index=False)

    print(f"[✓] Xuất toàn bộ DB → {out}")
    print(f"    Leads: {len(df_leads)} bản ghi")
    if df_reminders is not None:
        print(f"    Reminders: {len(df_reminders)} bản ghi")
    open_file(str(out))


# ──────────────────────────────────────────────
# [6] RÀ SOÁT SĐT MỚI TỪ BIO
# ──────────────────────────────────────────────

def tool_rescan_phone():
    choose_project()
    table = get_table()

    print("Tùy chọn:")
    print("  [1] Rà soát TẤT CẢ leads")
    print("  [2] Chỉ rà soát leads PENDING Zalo")
    c = input("  Nhập số (Mặc định 1): ").strip()
    only_pending = (c == "2")

    results = []
    with sqlite3.connect(config.DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        query = f"SELECT username, display_name, phone, bio, zalo_status FROM {table}"
        if only_pending:
            query += " WHERE zalo_status = 'pending'"
        cursor.execute(query)
        for row in cursor.fetchall():
            current_phone = (row["phone"] or "").strip()
            bio = row["bio"] or ""
            extracted = extract_phones(bio, max_results=5)
            if not extracted:
                continue
            if current_phone and current_phone in extracted:
                continue  # đã có số này rồi
            results.append({
                "username": row["username"],
                "display_name": row["display_name"],
                "current_phone": current_phone,
                "new_candidates": extracted,
                "zalo_status": row["zalo_status"] or "",
            })

    print(f"\nTìm được {len(results)} record có SĐT mới tiềm năng từ Bio.")
    if not results:
        return

    limit = 20
    for i, item in enumerate(results[:limit], 1):
        print(f"\n{i}. @{item['username']} | {item['display_name']} | zalo={item['zalo_status']}")
        print(f"   SĐT hiện tại : {item['current_phone'] or '<trống>'}")
        print(f"   SĐT mới tìm : {', '.join(item['new_candidates'])}")

    if len(results) > limit:
        print(f"\n... (còn {len(results) - limit} record nữa)")

    confirm = input("\n📝 Cập nhật SĐT mới vào DB không? (y/N): ").strip().lower()
    if confirm == "y":
        with sqlite3.connect(config.DB_PATH) as conn:
            cursor = conn.cursor()
            for item in results:
                new_phone = item["new_candidates"][0]
                cursor.execute(
                    f"UPDATE {table} SET phone = ?, zalo_status = 'pending' WHERE username = ?",
                    (new_phone, item["username"]),
                )
            conn.commit()
        print(f"[✓] Đã cập nhật {len(results)} record.")
    else:
        print("Không cập nhật DB.")


# ──────────────────────────────────────────────
# [7] XÓA LEADS CHẤT LƯỢNG THẤP
# ──────────────────────────────────────────────

def tool_delete_low_value():
    choose_project()
    table = get_table()

    print("\n⚠️  Tiêu chí xóa: GMV < 40,000,000 VNĐ VÀ Sold < 300 sản phẩm")
    confirm = input("Tiếp tục quét? (y/N): ").strip().lower()
    if confirm != "y":
        print("Đã hủy.")
        return

    with sqlite3.connect(config.DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        rows = cursor.execute(f"SELECT username, gmv, products_sold FROM {table}").fetchall()

        to_delete = []
        for row in rows:
            gmv_val = metrics_utils.parse_gmv_vnd(row["gmv"])
            sold_val = metrics_utils.parse_count_text(row["products_sold"])
            if gmv_val is not None and sold_val is not None:
                if gmv_val < 40_000_000 and sold_val < 300:
                    to_delete.append(row["username"])

        if not to_delete:
            print("Không có bản ghi nào cần xóa.")
            return

        print(f"\nSẽ xóa {len(to_delete)} leads chất lượng thấp.")
        final = input("Xác nhận XÓA? (y/N): ").strip().lower()
        if final == "y":
            cursor.executemany(
                f"DELETE FROM {table} WHERE username = ?",
                [(u,) for u in to_delete]
            )
            conn.commit()
            print(f"[✓] Đã xóa {len(to_delete)} bản ghi.")
        else:
            print("Đã hủy, không xóa.")


# ──────────────────────────────────────────────
# MENU CHÍNH
# ──────────────────────────────────────────────

MENU = {
    "1": ("Thống kê trạng thái Zalo",           tool_check_zalo_status),
    "2": ("Xuất Excel leads (LIVE / All)",       tool_export_leads),
    "3": ("Xuất Excel leads thất bại Zalo",      tool_export_failed_zalo),
    "4": ("Xuất Excel leads không có SĐT",       tool_export_no_phone),
    "5": ("Xuất toàn bộ DB (leads + reminders)", tool_export_full_db),
    "6": ("Rà soát SĐT mới từ Bio",              tool_rescan_phone),
    "7": ("Xóa leads chất lượng thấp",           tool_delete_low_value),
}

def main():
    while True:
        print("\n" + "=" * 55)
        print("        🛠️  ADMIN TOOLS - CILOA SYSTEM")
        print("=" * 55)
        for key, (label, _) in MENU.items():
            print(f"   [{key}] {label}")
        print("   [0] Thoát")
        print("=" * 55)

        choice = input("\n👉 Chọn công cụ: ").strip()

        if choice == "0":
            print("Tạm biệt!")
            break
        elif choice in MENU:
            label, fn = MENU[choice]
            print(f"\n{'─'*55}")
            print(f"  ▶ {label}")
            print(f"{'─'*55}")
            try:
                fn()
            except Exception as e:
                print(f"[LỖI] {e}")
        else:
            print("❌ Lựa chọn không hợp lệ.")

        input("\n↩ Nhấn Enter để quay lại menu...")

if __name__ == "__main__":
    main()
