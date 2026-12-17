"""
app/reports.py
Admin — occupancy, revenue, tenant list, and overdue summary reports.
"""

from .database import get_conn
from .utils import (
    header, ok, err, info, warn, go,
    table, inr, sc,
    bold, red, green, yellow, cyan, dim
)


def reports_menu():
    while True:
        header("📈  REPORTS")
        print("  1.  Occupancy Report")
        print("  2.  Full Revenue Report")
        print("  3.  Tenant List Report")
        print("  4.  Overdue Summary")
        print("  0.  Back")
        c = input("\n  Choose: ").strip()
        if   c == "1": _occupancy()
        elif c == "2": _revenue()
        elif c == "3": _tenants()
        elif c == "4": _overdue()
        elif c == "0": break
        else: err("Invalid option.")


def _occupancy():
    header("OCCUPANCY REPORT")
    conn = get_conn()
    rows = conn.execute("""
        SELECT r.room_number, r.floor, r.room_type,
               CASE r.is_ac WHEN 1 THEN 'AC' ELSE 'Non-AC' END,
               r.monthly_rent, r.status,
               COALESCE(t.name,'—') tenant, t.move_in_date
        FROM rooms r
        LEFT JOIN tenants t ON t.room_id=r.room_id AND t.status='Active'
        ORDER BY r.floor, r.room_number
    """).fetchall()
    total    = len(rows)
    occupied = sum(1 for r in rows if r[5] == "Occupied")
    conn.close()
    table(
        ["Room","Floor","Type","AC","Rent","Status","Tenant","Since"],
        [(r[0],r[1],r[2],r[3],inr(r[4]),sc(r[5]),r[6],r[7] or "—") for r in rows],
        [6, 5, 8, 7, 10, 13, 20, 12]
    )
    info(f"Occupancy: {occupied}/{total}  ({occupied/total*100:.1f}%)" if total else "No rooms.")
    go()


def _revenue():
    header("FULL REVENUE REPORT")
    conn = get_conn()
    rows = conn.execute("""
        SELECT month,
               SUM(amount)                                    total,
               SUM(CASE WHEN status='Paid' THEN amount END)  col,
               COUNT(*)                                       bills,
               SUM(status='Paid')                            paid_cnt
        FROM payments GROUP BY month ORDER BY MIN(due_date) DESC
    """).fetchall()
    conn.close()
    if not rows:
        info("No payment records found.")
        go()
        return
    table(
        ["Month","Billed","Collected","Pending","Paid/Total","Rate"],
        [(r[0], inr(r[1]), inr(r[2] or 0),
          inr((r[1] or 0)-(r[2] or 0)),
          f"{r[4]}/{r[3]}",
          f"{((r[2] or 0)/(r[1] or 1)*100):.1f}%") for r in rows],
        [14, 12, 12, 12, 12, 8]
    )
    grand = sum(r[2] or 0 for r in rows)
    info(f"Total collected (all months): {bold(inr(grand))}")
    go()


def _tenants():
    header("TENANT LIST REPORT")
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.tenant_id, t.name, t.phone, r.room_number,
               t.move_in_date, t.move_out_date, t.security_deposit, t.status
        FROM tenants t LEFT JOIN rooms r ON r.room_id=t.room_id
        ORDER BY t.status, t.name
    """).fetchall()
    conn.close()
    table(
        ["ID","Name","Phone","Room","Move-In","Move-Out","Deposit","Status"],
        [(r[0],r[1],r[2],r[3] or "—",r[4],r[5] or "—",inr(r[6]),sc(r[7])) for r in rows],
        [3, 18, 14, 6, 12, 12, 10, 10]
    )
    go()


def _overdue():
    header("OVERDUE PAYMENT SUMMARY")
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.name, t.phone, r.room_number,
               COUNT(*) months_due, SUM(p.amount) total
        FROM payments p
        JOIN tenants t ON t.tenant_id=p.tenant_id
        JOIN rooms   r ON r.room_id=p.room_id
        WHERE p.status='Overdue'
        GROUP BY p.tenant_id ORDER BY total DESC
    """).fetchall()
    conn.close()
    if not rows:
        info("No overdue payments — all clear! ✅")
        go()
        return
    table(
        ["Tenant","Phone","Room","Months Overdue","Total Due"],
        [(r[0],r[1],r[2],r[3],inr(r[4])) for r in rows],
        [20, 14, 6, 14, 12]
    )
    grand = sum(r[4] for r in rows)
    print(f"\n  {red(bold(f'Grand Total Overdue: {inr(grand)}'))}")
    go()
