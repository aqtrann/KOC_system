import sqlite3
import openpyxl
from openpyxl import Workbook
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DB_PATH = r'C:\Users\HG MEDIA\Desktop\CILOA_System\ciloa_leads.db'
OUTPUT_EXCEL = r'C:\Users\HG MEDIA\Desktop\CILOA_System\10_zalo_failed_leads.xlsx'

def export_failed_leads():
    print("--- DANG XUAT DANH SACH ZALO THAT BAI ---")
    
    if not os.path.exists(DB_PATH):
        print(f"Loi: Khong tim thay database tai {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Lay cac lead có trạng thái failed ở Zalo
    c.execute("SELECT username, display_name, phone, bio, profile_url FROM leads WHERE zalo_status = 'failed'")
    rows = c.fetchall()
    
    print(f"Tìm thấy {len(rows)} tài khoản gửi Zalo thất bại.")
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Zalo Failed"
    
    # Header
    ws.append(["Username", "Display Name", "Số Điện Thoại", "Bio", "TikTok URL"])
    
    for row in rows:
        ws.append(list(row))
            
    wb.save(OUTPUT_EXCEL)
    conn.close()
    
    print("------------------------------------------")
    print(f"HOAN THANH! Da xuat {len(rows)} lead vao file: {OUTPUT_EXCEL}")

if __name__ == "__main__":
    export_failed_leads()
