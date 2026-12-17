"""
app/maintenance.py
Admin — maintenance request tracking.
"""

from .database import get_conn
from .utils import (
    header, ok, err, info, go,
    table, ask, ask_choice, confirm,
    sc, today
)


def maintenance_menu():
    while True:
        header("🔧  MAINTENANCE REQUESTS")
        print("  1.  View All Requests")
        print("  2.  View Open / In-Progress")
        print("  3.  Log New Request")
        print("  4.  Update Request Status")
        print("  5.  View Resolved Requests")
        print("  0.  Back")
        c = input("\n  Choose: ").strip()
        if   c == "1": _all()
        elif c == "2": _open()
        elif c == "3": _log()
        elif c == "4": _update()
        elif c == "5": _resolved()
        elif c == "0": break
        else: err("Invalid option.")


def _all():
    header("ALL MAINTENANCE REQUESTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT m.request_id, r.room_number,
               COALESCE(t.name,'—') tenant,
               m.issue, m.priority, m.status, m.reported_on, m.resolved_on
        FROM maintenance m
        LEFT JOIN rooms   r ON r.room_id=m.room_id
        LEFT JOIN tenants t ON t.tenant_id=m.tenant_id
        ORDER BY m.status, m.reported_on DESC
    """).fetchall()
    conn.close()
    table(
        ["ID","Room","Tenant","Issue","Priority","Status","Reported","Resolved"],
        [(r[0],r[1] or "—",r[2],r[3][:28],sc(r[4]),sc(r[5]),r[6],r[7] or "—") for r in rows],
        [3, 6, 16, 28, 10, 13, 12, 12]
    )
    go()


def _open():
    header("OPEN / IN-PROGRESS REQUESTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT m.request_id, r.room_number,
               COALESCE(t.name,'—') tenant,
               m.issue, m.priority, m.status, m.reported_on
        FROM maintenance m
        LEFT JOIN rooms   r ON r.room_id=m.room_id
        LEFT JOIN tenants t ON t.tenant_id=m.tenant_id
        WHERE m.status IN ('Open','In-Progress')
        ORDER BY CASE m.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 m.reported_on
    """).fetchall()
    conn.close()
    if not rows:
        info("No open requests — all clear! ✅")
    else:
        table(
            ["ID","Room","Tenant","Issue","Priority","Status","Reported"],
            [(r[0],r[1] or "—",r[2],r[3][:28],sc(r[4]),sc(r[5]),r[6]) for r in rows],
            [3, 6, 16, 28, 10, 13, 12]
        )
    go()


def _log():
    header("LOG NEW MAINTENANCE REQUEST")
    conn = get_conn()
    rooms = conn.execute(
        "SELECT room_id, room_number FROM rooms ORDER BY floor, room_number"
    ).fetchall()
    conn.close()

    print("  Rooms:")
    for i, r in enumerate(rooms, 1):
        print(f"    {i:>2}.  Room {r['room_number']}")
    sel = input("  Select room [number]: ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(rooms)):
        err("Invalid selection.")
        go()
        return

    room     = rooms[int(sel)-1]
    issue    = ask("Describe the issue")
    priority = ask_choice("Priority", ["High","Medium","Low"])
    notes    = ask("Additional notes", req=False)

    conn = get_conn()
    t = conn.execute(
        "SELECT tenant_id FROM tenants WHERE room_id=? AND status='Active' LIMIT 1",
        (room["room_id"],)
    ).fetchone()
    conn.execute("""
        INSERT INTO maintenance (room_id,tenant_id,issue,reported_on,priority,notes)
        VALUES (?,?,?,?,?,?)
    """, (room["room_id"], t["tenant_id"] if t else None, issue, today(), priority, notes))
    conn.commit()
    conn.close()
    ok(f"Maintenance request logged for Room {room['room_number']}.")
    go()


def _update():
    header("UPDATE MAINTENANCE STATUS")
    rid = input("  Request ID: ").strip()
    conn = get_conn()
    req = conn.execute("SELECT * FROM maintenance WHERE request_id=?", (rid,)).fetchone()
    if not req:
        err(f"Request #{rid} not found.")
        conn.close()
        go()
        return

    info(f"Request #{rid}: {req['issue']}  —  {sc(req['status'])}")
    ns    = ask_choice("New Status", ["Open","In-Progress","Resolved"])
    notes = ask("Resolution notes", req=False)
    rd    = ask("Date Resolved (YYYY-MM-DD)", default=today()) if ns == "Resolved" else None

    conn.execute(
        "UPDATE maintenance SET status=?,resolved_on=?,notes=? WHERE request_id=?",
        (ns, rd, notes or req["notes"], rid)
    )
    conn.commit()
    conn.close()
    ok(f"Request #{rid} updated to '{ns}'.")
    go()


def _resolved():
    header("RESOLVED REQUESTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT m.request_id, r.room_number, m.issue, m.priority,
               m.reported_on, m.resolved_on
        FROM maintenance m
        LEFT JOIN rooms r ON r.room_id=m.room_id
        WHERE m.status='Resolved'
        ORDER BY m.resolved_on DESC LIMIT 20
    """).fetchall()
    conn.close()
    table(
        ["ID","Room","Issue","Priority","Reported","Resolved"],
        [(r[0],r[1] or "—",r[2][:30],sc(r[3]),r[4],r[5] or "—") for r in rows],
        [3, 6, 30, 10, 12, 12]
    )
    go()
