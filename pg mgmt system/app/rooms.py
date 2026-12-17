"""
app/rooms.py
Admin — room management (view, add, edit, status change, floor summary).
"""

from .database import get_conn
from .utils import (
    header, sub, ok, err, info, warn, go,
    table, ask, ask_choice, ask_float, ask_int, confirm,
    inr, sc
)


def rooms_menu():
    while True:
        header("🛏  ROOM MANAGEMENT")
        print("  1.  View All Rooms")
        print("  2.  View Vacant Rooms")
        print("  3.  Add New Room")
        print("  4.  Edit Room Details")
        print("  5.  Change Room Status")
        print("  6.  Floor-wise Summary")
        print("  0.  Back")
        c = input("\n  Choose: ").strip()
        if   c == "1": _view_all()
        elif c == "2": _view_vacant()
        elif c == "3": _add()
        elif c == "4": _edit()
        elif c == "5": _change_status()
        elif c == "6": _floor_summary()
        elif c == "0": break
        else: err("Invalid option.")


def _view_all():
    header("ALL ROOMS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT r.room_number, r.floor, r.room_type,
               CASE r.is_ac WHEN 1 THEN 'AC' ELSE 'Non-AC' END,
               r.monthly_rent, r.status,
               COALESCE(t.name,'—') tenant
        FROM rooms r
        LEFT JOIN tenants t ON t.room_id=r.room_id AND t.status='Active'
        ORDER BY r.floor, r.room_number
    """).fetchall()
    conn.close()
    table(
        ["Room", "Floor", "Type", "AC", "Rent/mo", "Status", "Tenant"],
        [(r[0],r[1],r[2],r[3],inr(r[4]),sc(r[5]),r[6]) for r in rows],
        [6, 5, 8, 7, 10, 13, 20]
    )
    go()


def _view_vacant():
    header("VACANT ROOMS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT room_number, floor, room_type,
               CASE is_ac WHEN 1 THEN 'AC' ELSE 'Non-AC' END,
               monthly_rent
        FROM rooms WHERE status='Vacant' ORDER BY floor, room_number
    """).fetchall()
    conn.close()
    table(
        ["Room", "Floor", "Type", "AC", "Rent/mo"],
        [(r[0],r[1],r[2],r[3],inr(r[4])) for r in rows],
        [6, 5, 8, 7, 10]
    )
    info(f"{len(rows)} vacant room(s) available.")
    go()


def _add():
    header("ADD NEW ROOM")
    rn   = ask("Room Number (e.g. 202)")
    fl   = ask_int("Floor Number", 1, 10)
    rt   = ask_choice("Room Type", ["Single", "Double", "Triple"])
    ac   = ask_choice("Air Conditioning", ["Yes", "No"])
    rent = ask_float("Monthly Rent (₹)")
    desc = ask("Description / Notes", req=False)
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO rooms (room_number,floor,room_type,is_ac,monthly_rent,description) VALUES (?,?,?,?,?,?)",
            (rn, fl, rt, 1 if ac == "Yes" else 0, rent, desc)
        )
        conn.commit()
        ok(f"Room {rn} added successfully!")
    except Exception as e:
        err(f"Could not add room: {e}")
    conn.close()
    go()


def _edit():
    header("EDIT ROOM")
    rn = ask("Room Number to edit")
    conn = get_conn()
    r = conn.execute("SELECT * FROM rooms WHERE room_number=?", (rn,)).fetchone()
    if not r:
        err(f"Room {rn} not found.")
        conn.close()
        go()
        return
    info("Press Enter to keep the current value.")
    rt   = ask("Room Type",     default=r["room_type"])
    ac   = ask_choice("AC?", ["Yes", "No"])
    rent = ask("Monthly Rent",  default=str(r["monthly_rent"]))
    desc = ask("Description",   default=r["description"] or "", req=False)
    conn.execute(
        "UPDATE rooms SET room_type=?,is_ac=?,monthly_rent=?,description=? WHERE room_number=?",
        (rt, 1 if ac=="Yes" else 0, float(rent), desc, rn)
    )
    conn.commit()
    conn.close()
    ok(f"Room {rn} updated!")
    go()


def _change_status():
    header("CHANGE ROOM STATUS")
    rn = ask("Room Number")
    conn = get_conn()
    r = conn.execute("SELECT status FROM rooms WHERE room_number=?", (rn,)).fetchone()
    if not r:
        err("Room not found.")
        conn.close()
        go()
        return
    info(f"Current status: {sc(r['status'])}")
    ns = ask_choice("New Status", ["Vacant", "Occupied", "Maintenance"])
    conn.execute("UPDATE rooms SET status=? WHERE room_number=?", (ns, rn))
    conn.commit()
    conn.close()
    ok(f"Room {rn} → {ns}")
    go()


def _floor_summary():
    header("FLOOR-WISE SUMMARY")
    conn = get_conn()
    floors = conn.execute("SELECT DISTINCT floor FROM rooms ORDER BY floor").fetchall()
    for f in floors:
        fl    = f["floor"]
        rows  = conn.execute(
            "SELECT room_number, room_type, status FROM rooms WHERE floor=? ORDER BY room_number",
            (fl,)
        ).fetchall()
        occ  = sum(1 for r in rows if r["status"] == "Occupied")
        vac  = sum(1 for r in rows if r["status"] == "Vacant")
        mnt  = sum(1 for r in rows if r["status"] == "Maintenance")
        sub(f"Floor {fl}  ─  {occ}/{len(rows)} occupied")
        for r in rows:
            print(f"    Room {r['room_number']:>4}  {r['room_type']:<8}  {sc(r['status'])}")
        print(f"\n    Occupied: {occ}  |  Vacant: {vac}  |  Maintenance: {mnt}")
    conn.close()
    go()


# ── Helper used by tenants module ─────────────────────────────────────────────

def get_vacant_rooms():
    conn = get_conn()
    rows = conn.execute(
        "SELECT room_id, room_number, room_type, monthly_rent, is_ac FROM rooms WHERE status='Vacant'"
    ).fetchall()
    conn.close()
    return rows
