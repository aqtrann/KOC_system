import sqlite3
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import openpyxl
except ImportError:
    print("Dang cai dat openpyxl...")
    os.system("pip install openpyxl")
    import openpyxl

# Them cot phone_checked neu chua co
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ciloa_leads.db")
conn_init = sqlite3.connect(DB_PATH)
try:
    conn_init.execute("ALTER TABLE leads ADD COLUMN phone_checked INTEGER DEFAULT 0")
    conn_init.commit()
except sqlite3.OperationalError:
    pass
conn_init.close()

EXCEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nhap_sdt.xlsx")

def export_to_excel():
    """Xuat danh sach KOL chua co SDT ra file Excel (chi hien KOL chua duoc kiem tra)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""SELECT username, display_name, bio, profile_url 
                 FROM leads 
                 WHERE (phone = '' OR phone IS NULL) 
                   AND bio != '' AND bio IS NOT NULL
                   AND phone_checked = 0""")
    rows = c.fetchall()
    conn.close()
    
    if not rows:
        print("\n  Khong con KOL nao can kiem tra!")
        print("  (Tat ca da duoc xu ly hoac danh dau 'bo qua')")
        return
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Nhap SDT"
    
    # Header
    headers = ["username", "display_name", "bio", "profile_url", "phone_nhap"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")
        cell.fill = openpyxl.styles.PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    
    # Ghi chu huong dan o dong 2
    ws.cell(row=2, column=5, value="Chi dien SDT cho KOL co SDT trong bio")
    ws.cell(row=2, column=5).font = openpyxl.styles.Font(italic=True, color="FF0000")
    
    # Data tu dong 3
    for i, r in enumerate(rows, 3):
        ws.cell(row=i, column=1, value=r[0])  # username
        ws.cell(row=i, column=2, value=r[1])  # display_name
        ws.cell(row=i, column=3, value=r[2])  # bio
        ws.cell(row=i, column=4, value=r[3])  # profile_url
        ws.cell(row=i, column=5, value="")     # phone_nhap
        
        # To mau cot phone_nhap
        ws.cell(row=i, column=5).fill = openpyxl.styles.PatternFill(start_color="FFFFCC", end_color="FFFFCC", fill_type="solid")
    
    # Auto-fit column width
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 60
    ws.column_dimensions['D'].width = 40
    ws.column_dimensions['E'].width = 30
    
    wb.save(EXCEL_PATH)
    print(f"\n  [OK] Da xuat {len(rows)} KOL ra file: {EXCEL_PATH}")
    print(f"\n  HUONG DAN:")
    print(f"  - Mo file Excel")
    print(f"  - Cot E (mau vang): CHI DIEN SDT cho KOL nao co SDT trong bio")
    print(f"  - KOL nao khong co SDT -> DE TRONG (tu dong bo qua)")
    print(f"  - Luu file -> quay lai day chon '2' de import")

def import_from_excel():
    """Doc file Excel va cap nhat SDT vao database"""
    if not os.path.exists(EXCEL_PATH):
        print(f"  [!] Khong tim thay file: {EXCEL_PATH}")
        print(f"  -> Hay chon '1' de xuat file truoc.")
        return
    
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb.active
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    count_phone = 0
    count_skip = 0
    
    for row in ws.iter_rows(min_row=3, values_only=True):  # Bat dau tu dong 3 (dong 2 la huong dan)
        username = row[0]
        phone_nhap = str(row[4]).strip() if row[4] else ""
        
        if not username:
            continue
        
        # Kiem tra username ton tai
        c.execute("SELECT phone FROM leads WHERE username = ?", (username,))
        existing = c.fetchone()
        if not existing:
            print(f"  [!] @{username} khong ton tai, bo qua.")
            continue
        
        if not phone_nhap or phone_nhap == "None" or phone_nhap.lower() == 'x':
            # Khong co SDT hoac go 'x' -> danh dau da kiem tra, KHONG hien lai lan sau
            c.execute("UPDATE leads SET phone_checked = 1 WHERE username = ?", (username,))
            count_skip += 1
        else:
            # Cap nhat SDT va reset zalo_status
            old_phone = existing[0] if existing[0] else ""
            new_phone = (old_phone + "," + phone_nhap) if old_phone else phone_nhap
            c.execute("UPDATE leads SET phone = ?, zalo_status = 'pending', phone_checked = 1 WHERE username = ?", (new_phone, username))
            count_phone += 1
            print(f"  [OK] @{username} -> SDT: {phone_nhap} (zalo = pending)")
    
    conn.commit()
    conn.close()
    
    print(f"\n  === KET QUA IMPORT ===")
    print(f"  Cap nhat SDT:        {count_phone} KOL (Zalo Bot se gui tu dong)")
    print(f"  Bo qua (khong SDT):  {count_skip} KOL (khong hien lai)")

def main():
    while True:
        print("\n" + "="*55)
        print("  TOOL CAP NHAT SDT BANG EXCEL")
        print("="*55)
        print(f"  File: {EXCEL_PATH}")
        print("="*55)
        print("  1. Xuat danh sach KOL chua co SDT ra Excel")
        print("  2. Import SDT tu Excel vao database")
        print("  3. Thoat")
        print("="*55)
        
        choice = input("\n  Chon [1-3]: ").strip()
        
        if choice == '1':
            export_to_excel()
        elif choice == '2':
            import_from_excel()
        elif choice == '3':
            print("  Tam biet!")
            break
        else:
            print("  [!] Lua chon khong hop le!")

if __name__ == "__main__":
    main()
