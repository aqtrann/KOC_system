import sqlite3
import pandas as pd
import os
import config

def export_full_database():
    print("--- DANG KET NOI DATABASE DE XUAT FILE EXCEL ---")
    
    db_path = config.DB_PATH
    output_file = os.path.join(config.BASE_DIR, "12_full_database_export.xlsx")
    
    try:
        conn = sqlite3.connect(db_path)
        
        # 1. Xuat bang leads
        print(" -> Dang doc bang 'leads'...")
        df_leads = pd.read_sql_query("SELECT * FROM leads", conn)
        
        # 2. Xuat bang zalo_reminders
        print(" -> Dang doc bang 'zalo_reminders'...")
        df_reminders = pd.read_sql_query("SELECT * FROM zalo_reminders", conn)
        
        # Luu vao Excel voi nhieu Sheet
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df_leads.to_excel(writer, sheet_name='Tat ca KOC (Leads)', index=False)
            df_reminders.to_excel(writer, sheet_name='Trang thai nhac nho (Reminders)', index=False)
            
        conn.close()
        print(f"\n[THANH CONG] Da xuat file tai: {output_file}")
        return output_file
        
    except Exception as e:
        print(f"[LOI] Khong the xuat database: {e}")
        return None

if __name__ == "__main__":
    export_full_database()
