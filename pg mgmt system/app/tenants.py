"""
app/tenants.py
Admin — tenant management (add, edit, search, checkout, profile).
"""

from .database import get_conn
from .utils import (
    header, sub, ok, err, info, warn, go,
    table, ask, ask_choice, ask_float, confirm,
    inr, sc, today
)
from .rooms import get_vacant_rooms


def tenants_menu():
    while True:
        header("👥  TENANT MANAGEMENT")
        print("  1.  View All Tenants")
        print("  2.  Search Tenant")
        print("  3.  Add New Tenant")
        print("  4.  Edit Tenant Details")
        print("  5.  Tenant Check-Out")
        print("  6.  View Tenant Profile")
        print("  0.  Back")
        c = input("\n  Choose: ").strip()
        if   c == "1": _view_all()
        elif c == "2": _search()
        elif c == "3": _add()
        elif c == "4": _edit()
        elif c == "5": _checkout()
        elif c == "6": _profile()
        elif c == "0": break
        else: err("Invalid option.")


def _view_all():
    header("ALL TENANTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.tenant_id, t.name, t.phone, r.room_number,
               r.room_type, t.move_in_date, t.security_deposit, t.status
        FROM tenants t LEFT JOIN rooms r ON r.room_id=t.room_id
        WHERE t.status='Active' ORDER BY t.name
    """).fetchall()
    conn.close()
    table(
        ["ID", "Name", "Phone", "Room", "Type", "Move-In", "Deposit", "Status"],
        [(r[0],r[1],r[2],r[3] or "—",r[4] or "—",r[5],inr(r[6]),sc(r[7])) for r in rows],
        [3, 18, 12, 6, 8, 12, 10, 10]
    )
    go()


def _search():
    header("SEARCH TENANT")
    kw = ask("Name or phone to search")
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.tenant_id, t.name, t.phone, r.room_number, t.status
        FROM tenants t LEFT JOIN rooms r ON r.room_id=t.room_id
        WHERE t.name LIKE ? OR t.phone LIKE ?
    """, (f"%{kw}%", f"%{kw}%")).fetchall()
    conn.close()
    if not rows:
        warn(f"No tenants found for '{kw}'.")
    else:
        table(["ID","Name","Phone","Room","Status"],
              [(r[0],r[1],r[2],r[3] or "—",sc(r[4])) for r in rows],
              [3, 20, 14, 6, 12])
    go()


def _add():
    header("ADD NEW TENANT")
    vacant = get_vacant_rooms()
    if not vacant:
        warn("No vacant rooms available right now.")
        go()
        return

    print("  Available Vacant Rooms:")
    for i, r in enumerate(vacant, 1):
        ac = "AC" if r["is_ac"] else "Non-AC"
        print(f"    {i}.  Room {r['room_number']} — {r['room_type']} {ac} — {inr(r['monthly_rent'])}/mo")

    sel = input("  Select room [number]: ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(vacant)):
        err("Invalid selection.")
        go()
        return
    room = vacant[int(sel)-1]

    sub("Personal Details")
    name   = ask("Full Name")
    phone  = ask("Phone Number")
    email  = ask("Email", req=False)
    pwd    = ask("Set Login Password", default="pass123")
    aadhar = ask("Aadhar / ID Number", req=False)
    ec     = ask("Emergency Contact",  req=False)

    sub("Stay & Finance")
    mi  = ask("Move-in Date (YYYY-MM-DD)", default=today())
    dep = ask_float(f"Security Deposit (₹)  [suggested: {inr(room['monthly_rent']*2)}]")

    if not confirm(f"Add '{name}' to Room {room['room_number']}?"):
        info("Cancelled.")
        go()
        return

    conn = get_conn()
    try:
        conn.execute("""
            INSERT INTO tenants
            (name,phone,email,password,aadhar,emergency_contact,room_id,move_in_date,security_deposit)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (name,phone,email,pwd,aadhar,ec,room["room_id"],mi,dep))
        conn.execute("UPDATE rooms SET status='Occupied' WHERE room_id=?", (room["room_id"],))
        conn.commit()
        ok(f"Tenant '{name}' added to Room {room['room_number']}!")
    except Exception as e:
        err(f"Could not add tenant: {e}")
    conn.close()
    go()


def _edit():
    header("EDIT TENANT")
    t = _pick_tenant()
    if not t:
        go()
        return
    info("Press Enter to keep the current value.")
    name  = ask("Full Name",         default=t["name"])
    phone = ask("Phone Number",      default=t["phone"])
    email = ask("Email",             default=t["email"] or "", req=False)
    aadhar= ask("Aadhar / ID",       default=t["aadhar"] or "", req=False)
    ec    = ask("Emergency Contact", default=t["emergency_contact"] or "", req=False)
    conn = get_conn()
    conn.execute("UPDATE tenants SET name=?,phone=?,email=?,aadhar=?,emergency_contact=? WHERE tenant_id=?",
                 (name,phone,email,aadhar,ec,t["tenant_id"]))
    conn.commit()
    conn.close()
    ok(f"Tenant '{name}' updated!")
    go()


def _checkout():
    header("TENANT CHECK-OUT")
    t = _pick_tenant()
    if not t:
        go()
        return

    conn = get_conn()
    room = conn.execute("SELECT room_number FROM rooms WHERE room_id=?",
                        (t["room_id"],)).fetchone()
    unpaid = conn.execute(
        "SELECT COUNT(*) c FROM payments WHERE tenant_id=? AND status!='Paid'",
        (t["tenant_id"],)
    ).fetchone()["c"]
    conn.close()

    info(f"Checking out: {t['name']} — Room {room['room_number'] if room else '—'}")
    if unpaid:
        warn(f"{unpaid} unpaid rent record(s) remain for this tenant.")

    mo = ask("Move-out Date (YYYY-MM-DD)", default=today())
    if not confirm(f"Confirm check-out of '{t['name']}'?"):
        info("Cancelled.")
        go()
        return

    conn = get_conn()
    conn.execute("UPDATE tenants SET status='Inactive', move_out_date=? WHERE tenant_id=?",
                 (mo, t["tenant_id"]))
    conn.execute("UPDATE rooms SET status='Vacant' WHERE room_id=?", (t["room_id"],))
    conn.commit()
    conn.close()
    ok(f"{t['name']} checked out. Room {room['room_number'] if room else ''} is now Vacant.")
    go()


def _profile():
    header("TENANT PROFILE")
    t = _pick_tenant(active_only=False)
    if not t:
        go()
        return

    conn = get_conn()
    r = conn.execute("""
        SELECT r.room_number, r.room_type, r.monthly_rent,
               CASE r.is_ac WHEN 1 THEN 'AC' ELSE 'Non-AC' END ac
        FROM rooms r WHERE r.room_id=?
    """, (t["room_id"],)).fetchone() if t["room_id"] else None

    pays = conn.execute("""
        SELECT month, amount, due_date, paid_date, method, status
        FROM payments WHERE tenant_id=? ORDER BY due_date DESC LIMIT 8
    """, (t["tenant_id"],)).fetchall()
    conn.close()

    sub("Personal Information")
    print(f"  Name             : {t['name']}")
    print(f"  Phone            : {t['phone']}")
    print(f"  Email            : {t['email'] or '—'}")
    print(f"  Aadhar           : {t['aadhar'] or '—'}")
    print(f"  Emergency Contact: {t['emergency_contact'] or '—'}")

    sub("Accommodation")
    if r:
        print(f"  Room             : {r['room_number']} ({r['room_type']}, {r['ac']})")
        print(f"  Monthly Rent     : {inr(r['monthly_rent'])}")
    print(f"  Move-in Date     : {t['move_in_date']}")
    print(f"  Move-out Date    : {t['move_out_date'] or '—'}")
    print(f"  Security Deposit : {inr(t['security_deposit'])}")
    print(f"  Status           : {sc(t['status'])}")

    sub("Recent Payments")
    if pays:
        table(
            ["Month","Amount","Due","Paid","Method","Status"],
            [(p["month"],inr(p["amount"]),p["due_date"],
              p["paid_date"] or "—",p["method"] or "—",sc(p["status"])) for p in pays],
            [14, 10, 12, 12, 8, 12]
        )
    else:
        info("No payment records found.")
    go()


# ── Shared helper ─────────────────────────────────────────────────────────────

def _pick_tenant(active_only=True):
    kw = ask("Enter Tenant ID or name")
    conn = get_conn()
    status_clause = "AND status='Active'" if active_only else ""
    if kw.isdigit():
        rows = conn.execute(
            f"SELECT * FROM tenants WHERE tenant_id=? {status_clause}", (int(kw),)
        ).fetchall()
    else:
        rows = conn.execute(
            f"SELECT * FROM tenants WHERE name LIKE ? {status_clause}", (f"%{kw}%",)
        ).fetchall()
    conn.close()
    if not rows:
        warn("No tenant found.")
        return None
    if len(rows) == 1:
        return dict(rows[0])
    print("  Multiple matches:")
    for r in rows:
        print(f"    {r['tenant_id']}.  {r['name']}  —  {r['phone']}")
    tid = input("  Enter Tenant ID: ").strip()
    for r in rows:
        if str(r["tenant_id"]) == tid:
            return dict(r)
    warn("ID not found in results.")
    return None
