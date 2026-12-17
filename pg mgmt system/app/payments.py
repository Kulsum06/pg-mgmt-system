"""
app/payments.py
Admin — rent payments (record, generate bills, view overdue, revenue report).
"""

from .database import get_conn
from .utils import (
    header, sub, ok, err, info, warn, go,
    table, ask, ask_choice, ask_float, confirm,
    inr, sc, today, month_now,
    bold, red, green, yellow, dim
)
from datetime import date


def payments_menu():
    while True:
        header("💰  PAYMENT MANAGEMENT")
        print("  1.  View Payments (This Month)")
        print("  2.  Record Rent Payment")
        print("  3.  Generate Bills for a Month")
        print("  4.  View Overdue Payments")
        print("  5.  Payment History by Tenant")
        print("  6.  Monthly Revenue Report")
        print("  7.  Mark Pending as Overdue")
        print("  0.  Back")
        c = input("\n  Choose: ").strip()
        if   c == "1": _this_month()
        elif c == "2": _record()
        elif c == "3": _generate()
        elif c == "4": _overdue()
        elif c == "5": _history()
        elif c == "6": _revenue()
        elif c == "7": _mark_overdue()
        elif c == "0": break
        else: err("Invalid option.")


def _this_month():
    ml = month_now()
    header(f"PAYMENTS — {ml}")
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.name, r.room_number, p.amount,
               p.due_date, p.paid_date, p.method, p.status
        FROM payments p
        JOIN tenants t ON t.tenant_id=p.tenant_id
        JOIN rooms   r ON r.room_id=p.room_id
        WHERE p.month=? ORDER BY p.status, t.name
    """, (ml,)).fetchall()
    conn.close()
    table(
        ["Tenant","Room","Amount","Due","Paid","Method","Status"],
        [(r[0],r[1],inr(r[2]),r[3],r[4] or "—",r[5] or "—",sc(r[6])) for r in rows],
        [18, 6, 10, 12, 12, 8, 12]
    )
    _month_summary(ml)
    go()


def _record():
    header("RECORD PAYMENT")
    conn = get_conn()
    rows = conn.execute("""
        SELECT p.payment_id, t.name, r.room_number, p.amount, p.month, p.status
        FROM payments p
        JOIN tenants t ON t.tenant_id=p.tenant_id
        JOIN rooms   r ON r.room_id=p.room_id
        WHERE p.status IN ('Pending','Overdue')
        ORDER BY p.status DESC, t.name
    """).fetchall()
    conn.close()

    if not rows:
        info("No pending payments found.")
        go()
        return

    print("  Pending / Overdue Payments:")
    for i, r in enumerate(rows, 1):
        print(f"  {i:>2}.  [{sc(r['status'])}]  {r['name']:<20}  Room {r['room_number']:>4}  {inr(r['amount'])}  ({r['month']})")

    sel = input("\n  Select payment number: ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(rows)):
        err("Invalid selection.")
        go()
        return

    p      = rows[int(sel)-1]
    amt    = ask_float(f"Amount Received (₹)  [expected: {inr(p['amount'])}]")
    method = ask_choice("Payment Method", ["UPI","Cash","NEFT","Cheque","Other"])
    pd     = ask("Date Paid (YYYY-MM-DD)", default=today())
    notes  = ask("Notes", req=False)

    if not confirm("Confirm this payment?"):
        info("Cancelled.")
        go()
        return

    conn = get_conn()
    conn.execute(
        "UPDATE payments SET status='Paid',amount=?,method=?,paid_date=?,notes=? WHERE payment_id=?",
        (amt, method, pd, notes, p["payment_id"])
    )
    conn.commit()
    conn.close()
    ok(f"Payment of {inr(amt)} recorded for {p['name']}!")
    go()


def _generate():
    header("GENERATE RENT BILLS")
    ml  = ask("Month label (e.g. May 2026)")
    due = ask("Due Date (YYYY-MM-DD)", default=today())

    conn = get_conn()
    existing = conn.execute(
        "SELECT COUNT(*) c FROM payments WHERE month=?", (ml,)
    ).fetchone()["c"]
    if existing:
        warn(f"Bills for '{ml}' already exist ({existing} records).")
        if not confirm("Skip existing and generate only new ones?"):
            conn.close()
            go()
            return

    active = conn.execute("""
        SELECT t.tenant_id, r.room_id, r.monthly_rent
        FROM tenants t JOIN rooms r ON r.room_id=t.room_id
        WHERE t.status='Active'
    """).fetchall()

    count = 0
    for t in active:
        ex = conn.execute("SELECT 1 FROM payments WHERE tenant_id=? AND month=?",
                          (t["tenant_id"], ml)).fetchone()
        if not ex:
            conn.execute(
                "INSERT INTO payments (tenant_id,room_id,amount,month,due_date) VALUES (?,?,?,?,?)",
                (t["tenant_id"], t["room_id"], t["monthly_rent"], ml, due)
            )
            count += 1

    conn.commit()
    conn.close()
    ok(f"Generated {count} bill(s) for '{ml}' — due {due}.")
    go()


def _overdue():
    header("OVERDUE PAYMENTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.name, r.room_number, p.amount, p.month, p.due_date, t.phone
        FROM payments p
        JOIN tenants t ON t.tenant_id=p.tenant_id
        JOIN rooms   r ON r.room_id=p.room_id
        WHERE p.status='Overdue' ORDER BY p.due_date
    """).fetchall()
    conn.close()
    if not rows:
        info("No overdue payments — all clear! ✅")
    else:
        table(["Tenant","Room","Amount","Month","Due Date","Phone"],
              [(r[0],r[1],inr(r[2]),r[3],r[4],r[5]) for r in rows],
              [18, 6, 10, 14, 12, 14])
        warn(f"Total overdue: {inr(sum(r['amount'] for r in rows))}")
    go()


def _history():
    header("PAYMENT HISTORY BY TENANT")
    kw = ask("Tenant name or ID")
    conn = get_conn()
    if kw.isdigit():
        t = conn.execute("SELECT tenant_id, name FROM tenants WHERE tenant_id=?",
                         (int(kw),)).fetchone()
    else:
        t = conn.execute("SELECT tenant_id, name FROM tenants WHERE name LIKE ? LIMIT 1",
                         (f"%{kw}%",)).fetchone()
    if not t:
        err("Tenant not found.")
        conn.close()
        go()
        return

    rows = conn.execute("""
        SELECT month, amount, due_date, paid_date, method, status, notes
        FROM payments WHERE tenant_id=? ORDER BY due_date DESC
    """, (t["tenant_id"],)).fetchall()
    conn.close()

    info(f"History for: {t['name']}")
    table(
        ["Month","Amount","Due","Paid","Method","Status","Notes"],
        [(r[0],inr(r[1]),r[2],r[3] or "—",r[4] or "—",sc(r[5]),r[6] or "—") for r in rows],
        [14, 10, 12, 12, 8, 12, 18]
    )
    paid = sum(r["amount"] for r in rows if r["status"] == "Paid")
    info(f"Total paid by {t['name']}: {inr(paid)}")
    go()


def _revenue():
    header("MONTHLY REVENUE REPORT")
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
    table(
        ["Month","Billed","Collected","Pending","Paid/Total","Rate%"],
        [(r[0], inr(r[1]), inr(r[2] or 0),
          inr((r[1] or 0)-(r[2] or 0)),
          f"{r[4]}/{r[3]}",
          f"{((r[2] or 0)/(r[1] or 1)*100):.1f}%") for r in rows],
        [14, 12, 12, 12, 12, 8]
    )
    go()


def _mark_overdue():
    header("MARK PAST-DUE AS OVERDUE")
    conn = get_conn()
    res = conn.execute(
        "UPDATE payments SET status='Overdue' WHERE status='Pending' AND due_date < ?",
        (today(),)
    )
    conn.commit()
    n = res.rowcount
    conn.close()
    if n:
        ok(f"Marked {n} payment(s) as Overdue.")
    else:
        info("No pending payments past their due date.")
    go()


def _month_summary(ml):
    conn = get_conn()
    s = conn.execute("""
        SELECT SUM(amount) total,
               SUM(CASE WHEN status='Paid'    THEN amount END) col,
               SUM(CASE WHEN status='Overdue' THEN amount END) ov,
               SUM(CASE WHEN status='Pending' THEN amount END) pend
        FROM payments WHERE month=?
    """, (ml,)).fetchone()
    conn.close()
    sub(f"Summary — {ml}")
    t = s["total"] or 0
    print(f"  Total Billed  : {bold(inr(t))}")
    print(f"  {green('Collected')}     : {green(inr(s['col'] or 0))}")
    print(f"  {yellow('Pending')}       : {yellow(inr(s['pend'] or 0))}")
    if s["ov"]:
        print(f"  {red('Overdue')}       : {red(inr(s['ov']))}")
    if t:
        pct_val = f"{((s['col'] or 0)/t*100):.1f}%"
        print(f"  Collection %  : {bold(pct_val)}")
