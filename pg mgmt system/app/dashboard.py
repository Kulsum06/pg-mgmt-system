"""
app/dashboard.py
Admin dashboard — live overview of the PG.
"""

from .database import get_conn
from .utils import (
    header, sub, ok, info, warn, go,
    inr, sc, month_now,
    bold, red, green, yellow, cyan, dim
)


def show_dashboard():
    header("📊  ADMIN DASHBOARD")
    conn = get_conn()

    rooms = conn.execute("""
        SELECT COUNT(*) t,
            SUM(status='Occupied')    o,
            SUM(status='Vacant')      v,
            SUM(status='Maintenance') m
        FROM rooms
    """).fetchone()

    tenants = conn.execute(
        "SELECT COUNT(*) c FROM tenants WHERE status='Active'"
    ).fetchone()

    ml  = month_now()
    pay = conn.execute("""
        SELECT
            SUM(amount)                                       total,
            SUM(CASE WHEN status='Paid'    THEN amount END)   col,
            SUM(CASE WHEN status='Overdue' THEN amount END)   ov,
            SUM(CASE WHEN status='Pending' THEN amount END)   pend,
            SUM(status='Paid')    paid_cnt,
            SUM(status='Overdue') ov_cnt
        FROM payments WHERE month=?
    """, (ml,)).fetchone()

    maint   = conn.execute("SELECT COUNT(*) c FROM maintenance WHERE status IN ('Open','In-Progress')").fetchone()
    notices = conn.execute("SELECT title, category, created_on FROM notices ORDER BY created_on DESC LIMIT 3").fetchall()
    conn.close()

    # ── Occupancy ──────────────────────────────────────
    sub("Occupancy")
    total = rooms["t"] or 1
    occ   = rooms["o"] or 0
    pct   = occ / total * 100
    bar   = int(22 * pct / 100)
    col   = green if pct >= 70 else (yellow if pct >= 40 else red)

    print(f"  Total Rooms     : {bold(str(rooms['t']))}  |  Active Tenants: {bold(str(tenants['c']))}")
    print(f"  {green('Occupied')}        : {green(str(rooms['o']))}  |  {red('Vacant')}: {red(str(rooms['v']))}  |  {yellow('Maintenance')}: {yellow(str(rooms['m']))}")
    print(f"  Occupancy Rate  : {bold(f'{pct:.1f}%')}")
    print(f"  [{col('█'*bar)}{dim('░'*(22-bar))}]")

    # ── Rent ───────────────────────────────────────────
    sub(f"Rent — {ml}")
    t   = pay["total"]    or 0
    c   = pay["col"]      or 0
    ov  = pay["ov"]       or 0
    pnd = pay["pend"]     or 0
    cpct = (c / t * 100) if t else 0
    cbar = int(22 * cpct / 100)
    col2 = green if cpct >= 80 else (yellow if cpct >= 50 else red)

    print(f"  Total Billed    : {bold(inr(t))}")
    print(f"  {green('Collected')}       : {green(bold(inr(c)))}  ({pay['paid_cnt'] or 0} tenants)")
    print(f"  {yellow('Pending')}         : {yellow(inr(pnd))}")
    if ov:
        print(f"  {red('Overdue')}         : {red(bold(inr(ov)))}  ({pay['ov_cnt'] or 0} tenants)  ⚠")
    print(f"  Collection Rate : {bold(f'{cpct:.1f}%')}")
    print(f"  [{col2('█'*cbar)}{dim('░'*(22-cbar))}]")

    # ── Maintenance ────────────────────────────────────
    sub("Maintenance")
    if maint["c"] == 0:
        print(f"  {green('✔')}  No open requests — all clear!")
    else:
        print(f"  {yellow('⚠')}  {bold(str(maint['c']))} open maintenance request(s)")

    # ── Notices ────────────────────────────────────────
    if notices:
        sub("Recent Notices")
        for n in notices:
            print(f"  [{n['created_on']}]  {n['title']}  {dim('('+n['category']+')')}")

    go()
