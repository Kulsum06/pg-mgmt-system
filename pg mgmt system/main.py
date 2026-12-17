"""
SATYA ELITE PG Management System
==============================
Run this file to start:
    python main.py
"""

from app.database import init_db
from app.utils    import cyan, bold, green, dim, err
from app.admin    import admin_login
from app.user     import user_login


def main():
    init_db()
    while True:
        print(f"\n{'='*50}")
        print(f"   🏠  SATYA ELITE PG Management System")
        print(f"{'='*50}")
        print(f"  {bold('1.')} {green('Admin Login')}  {dim('— Full access')}")
        print(f"  {bold('2.')} {cyan('Tenant Login')} {dim('— Tenant portal')}")
        print(f"  {bold('0.')} {dim('Exit')}")
        print(f"{'='*50}")
        c = input("\n  Choose [1/2/0]: ").strip()
        if   c == "1": admin_login()
        elif c == "2": user_login()
        elif c == "0":
            print(f"\n  {green('Goodbye! 👋')}\n")
            break
        else:
            err("Enter 1, 2, or 0.")


if __name__ == "__main__":
    main()
