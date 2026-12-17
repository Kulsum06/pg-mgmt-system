"""
app/admin.py
Admin login + full admin menu (dashboard, rooms, tenants,
payments, maintenance, notices, reports).
"""

from .utils import (
    header, sub, ok, err, info, warn, go,
    table, ask, ask_choice, ask_float, confirm,
    inr, sc, today, month_now,
    bold, red, green, yellow, cyan, dim
)
from .database import get_conn
from . import rooms as rm
from . import tenants as tn
from . import payments as py
from . import maintenance as mt
from . import notices as nt
from . import reports as rp
from . import dashboard as db

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"


# ── Login ─────────────────────────────────────────────────────────────────────

def admin_login():
    header("ADMIN LOGIN")
    print(f"  {dim('Default → username: admin   password: admin123')}\n")
    u = input("  Username : ").strip()
    p = input("  Password : ").strip()
    if u == ADMIN_USER and p == ADMIN_PASS:
        ok("Login successful! Welcome, Admin.")
        go()
        admin_menu()
    else:
        err("Wrong username or password.")
        go()


# ── Main Admin Menu ───────────────────────────────────────────────────────────

def admin_menu():
    while True:
        print(f"\n{cyan('  ┌' + '─'*46 + '┐')}")
        print(f"{cyan('  │')}  {bold('🔑  ADMIN PANEL'):<46}{cyan('│')}")
        print(f"{cyan('  ├' + '─'*46 + '┤')}")
        print(f"{cyan('  │')}  1.  {green('Dashboard')}                            {cyan('│')}")
        print(f"{cyan('  │')}  2.  {yellow('Room Management')}                      {cyan('│')}")
        print(f"{cyan('  │')}  3.  {yellow('Tenant Management')}                    {cyan('│')}")
        print(f"{cyan('  │')}  4.  {yellow('Payment Management')}                   {cyan('│')}")
        print(f"{cyan('  │')}  5.  {yellow('Maintenance Requests')}                 {cyan('│')}")
        print(f"{cyan('  │')}  6.  {yellow('Notices & Announcements')}              {cyan('│')}")
        print(f"{cyan('  │')}  7.  {yellow('Reports')}                              {cyan('│')}")
        print(f"{cyan('  │')}  0.  {dim('Logout')}                               {cyan('│')}")
        print(f"{cyan('  └' + '─'*46 + '┘')}")
        c = input("\n  Choose: ").strip()
        if   c == "1": db.show_dashboard()
        elif c == "2": rm.rooms_menu()
        elif c == "3": tn.tenants_menu()
        elif c == "4": py.payments_menu()
        elif c == "5": mt.maintenance_menu()
        elif c == "6": nt.notices_menu()
        elif c == "7": rp.reports_menu()
        elif c == "0":
            info("Logged out.")
            break
        else:
            err("Invalid option. Choose 0–7.")
