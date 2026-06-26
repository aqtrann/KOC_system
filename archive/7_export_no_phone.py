import sqlite3
import openpyxl
from openpyxl import Workbook
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DB_PATH = r'C:\Users\HG MEDIA\Desktop\CILOA_System\ciloa_leads.db'
OUTPUT_EXCEL = r'C:\Users\HG MEDIA\Desktop\CILOA_System\7_leads_no_phone.xlsx'

def export_no_phone_leads():
    print("--- DANG XUAT DANH SACH KOC KHONG CO SĐT ---")
    
    if not os.path.exists(DB_PATH):
        print(f"Loi: Khong tim thay database tai {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Lay cac lead vẫn chưa có SĐT sau khi đã quét nâng cao
    c.execute("SELECT username, display_name, followers, bio, profile_url FROM leads WHERE phone IS NULL OR phone = ''")
    rows = c.fetchall()
    
    print(f"Tìm thấy {len(rows)} tài khoản thực sự không có SĐT trong Bio.")
    
    wb = Workbook()
    ws = wb.active
    ws.title = "KOC No Phone"
    
    # Header
    ws.append(["Username", "Display Name", "Followers", "Bio", "TikTok URL"])
    
    for row in rows:
        ws.append(list(row))
            
    wb.save(OUTPUT_EXCEL)
    conn.close()
    
    print("------------------------------------------")
    print(f"HOAN THANH! Da xuat {len(rows)} lead vao file: {OUTPUT_EXCEL}")
    print("Ban hay mo file nay de kiem tra thu cong nhe.")

if __name__ == "__main__":
    export_no_phone_leads()
