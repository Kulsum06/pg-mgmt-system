"""
app/user.py
Tenant login and self-service portal.
"""

from .utils import (
    header, sub, ok, err, info, warn, go,
    table, ask, ask_choice, confirm,
    inr, sc, today, month_now,
    bold, red, green, yellow, cyan, dim
)
from .database import get_conn


# ── Login ─────────────────────────────────────────────────────────────────────

def user_login():
    header("TENANT LOGIN")
    print(f"  {dim('Use your registered phone number and password.')}")
    print(f"  {dim('Demo password for all tenants: pass123')}\n")
    phone = input("  Phone Number : ").strip()
    pwd   = input("  Password     : ").strip()

    conn  = get_conn()
    t     = conn.execute(
        "SELECT * FROM tenants WHERE phone=? AND password=? AND status='Active'",
        (phone, pwd)
    ).fetchone()
    conn.close()

    if t:
        ok(f"Welcome, {t['name']}! 👋")
        go()
        user_menu(dict(t))
    else:
        err("Wrong phone number or password. (Account may also be inactive.)")
        go()


# ── Tenant Menu ───────────────────────────────────────────────────────────────

def user_menu(tenant):
    while True:
        name = tenant["name"].split()[0]          # first name only
        print(f"\n{cyan('  ┌' + '─'*46 + '┐')}")
        print(f"{cyan('  │')}  {bold('👤  TENANT PORTAL')}  {dim('Hi, '+name+'!'):<26}{cyan('│')}")
        print(f"{cyan('  ├' + '─'*46 + '┤')}")
        print(f"{cyan('  │')}  1.  {green('My Profile')}                           {cyan('│')}")
        print(f"{cyan('  │')}  2.  {yellow('My Room Details')}                      {cyan('│')}")
        print(f"{cyan('  │')}  3.  {yellow('My Payments')}                          {cyan('│')}")
        print(f"{cyan('  │')}  4.  {yellow('Raise Maintenance Request')}            {cyan('│')}")
        print(f"{cyan('  │')}  5.  {yellow('View My Maintenance Requests')}         {cyan('│')}")
        print(f"{cyan('  │')}  6.  {yellow('View PG Notices')}                      {cyan('│')}")
        print(f"{cyan('  │')}  7.  {yellow('Change Password')}                      {cyan('│')}")
        print(f"{cyan('  │')}  0.  {dim('Logout')}                               {cyan('│')}")
        print(f"{cyan('  └' + '─'*46 + '┘')}")
        c = input("\n  Choose: ").strip()
        if   c == "1": _profile(tenant)
        elif c == "2": _room(tenant)
        elif c == "3": _payments(tenant)
        elif c == "4": _raise_maintenance(tenant)
        elif c == "5": _my_maintenance(tenant)
        elif c == "6": _notices()
        elif c == "7": _change_password(tenant)
        elif c == "0":
            info("Logged out.")
            break
        else:
            err("Invalid option. Choose 0–7.")


# ── My Profile ────────────────────────────────────────────────────────────────

def _profile(tenant):
    header("MY PROFILE")
    conn = get_conn()
    t = conn.execute("SELECT * FROM tenants WHERE tenant_id=?",
                     (tenant["tenant_id"],)).fetchone()
    conn.close()
    sub("Personal Details")
    print(f"  Full Name        : {bold(t['name'])}")
    print(f"  Phone            : {t['phone']}")
    print(f"  Email            : {t['email'] or '—'}")
    print(f"  Aadhar / ID      : {t['aadhar'] or '—'}")
    print(f"  Emergency Contact: {t['emergency_contact'] or '—'}")
    sub("Stay Details")
    print(f"  Move-in Date     : {t['move_in_date']}")
    print(f"  Security Deposit : {bold(inr(t['security_deposit']))}")
    print(f"  Account Status   : {sc(t['status'])}")
    go()


# ── My Room ───────────────────────────────────────────────────────────────────

def _room(tenant):
    header("MY ROOM")
    if not tenant.get("room_id"):
        warn("No room assigned to your account.")
        go()
        return
    conn = get_conn()
    r = conn.execute("SELECT * FROM rooms WHERE room_id=?",
                     (tenant["room_id"],)).fetchone()
    conn.close()
    if not r:
        warn("Room details not found.")
        go()
        return
    sub("Room Information")
    print(f"  Room Number      : {bold(r['room_number'])}")
    print(f"  Floor            : Floor {r['floor']}")
    print(f"  Room Type        : {r['room_type']}")
    print(f"  Air Conditioning : {'Yes ❄' if r['is_ac'] else 'No'}")
    print(f"  Monthly Rent     : {bold(inr(r['monthly_rent']))}")
    print(f"  Room Status      : {sc(r['status'])}")
    if r["description"]:
        print(f"  Notes            : {r['description']}")
    go()


# ── My Payments ───────────────────────────────────────────────────────────────

def _payments(tenant):
    header("MY PAYMENTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT month, amount, due_date, paid_date, method, status
        FROM payments WHERE tenant_id=?
        ORDER BY due_date DESC
    """, (tenant["tenant_id"],)).fetchall()
    conn.close()

    if not rows:
        info("No payment records found.")
        go()
        return

    table(
        ["Month", "Amount", "Due Date", "Paid Date", "Method", "Status"],
        [(r["month"], inr(r["amount"]), r["due_date"],
          r["paid_date"] or "—", r["method"] or "—", sc(r["status"]))
         for r in rows],
        [14, 10, 12, 12, 8, 12]
    )

    total_paid = sum(r["amount"] for r in rows if r["status"] == "Paid")
    still_due  = sum(r["amount"] for r in rows if r["status"] != "Paid")

    sub("Summary")
    print(f"  {green('Total Paid')}  : {green(bold(inr(total_paid)))}")
    if still_due:
        print(f"  {red('Still Due')}   : {red(bold(inr(still_due)))}")
    else:
        print(f"  {green('All dues cleared!')} ✅")
    go()


# ── Raise Maintenance ─────────────────────────────────────────────────────────

def _raise_maintenance(tenant):
    header("RAISE MAINTENANCE REQUEST")
    if not tenant.get("room_id"):
        warn("No room assigned. Contact the admin.")
        go()
        return

    conn = get_conn()
    r = conn.execute("SELECT room_number FROM rooms WHERE room_id=?",
                     (tenant["room_id"],)).fetchone()
    conn.close()
    info(f"Submitting for Room {r['room_number'] if r else tenant['room_id']}")

    issue    = ask("Describe the issue clearly")
    priority = ask_choice("How urgent is this?", ["High", "Medium", "Low"])
    notes    = ask("Any extra details?", req=False)

    conn = get_conn()
    conn.execute("""
        INSERT INTO maintenance (room_id, tenant_id, issue, reported_on, priority, notes)
        VALUES (?,?,?,?,?,?)
    """, (tenant["room_id"], tenant["tenant_id"], issue, today(), priority, notes))
    conn.commit()
    conn.close()

    ok("Maintenance request submitted successfully!")
    info("The admin will look into it soon.")
    go()


# ── My Maintenance Requests ───────────────────────────────────────────────────

def _my_maintenance(tenant):
    header("MY MAINTENANCE REQUESTS")
    conn = get_conn()
    rows = conn.execute("""
        SELECT request_id, issue, priority, status, reported_on, resolved_on, notes
        FROM maintenance WHERE tenant_id=?
        ORDER BY reported_on DESC
    """, (tenant["tenant_id"],)).fetchall()
    conn.close()

    if not rows:
        info("You have not raised any maintenance requests.")
        go()
        return

    table(
        ["ID", "Issue", "Priority", "Status", "Reported", "Resolved"],
        [(r["request_id"], r["issue"][:30], sc(r["priority"]),
          sc(r["status"]), r["reported_on"], r["resolved_on"] or "—")
         for r in rows],
        [3, 30, 10, 13, 12, 12]
    )
    go()


# ── View Notices ──────────────────────────────────────────────────────────────

def _notices():
    header("PG NOTICES & ANNOUNCEMENTS")
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM notices ORDER BY created_on DESC"
    ).fetchall()
    conn.close()

    if not rows:
        info("No notices at the moment.")
        go()
        return

    cat_col = {"Rent": yellow, "Rules": red, "Event": green, "General": cyan}
    for r in rows:
        col = cat_col.get(r["category"], cyan)
        print(f"\n  {cyan('━'*48)}")
        print(f"  {bold(r['title'])}")
        print(f"  {col('['+r['category']+']')}  {dim(r['created_on'])}")
        print(f"  {r['message']}")
    print(f"\n  {cyan('━'*48)}")
    go()


# ── Change Password ───────────────────────────────────────────────────────────

def _change_password(tenant):
    header("CHANGE PASSWORD")
    old = input("  Current Password : ").strip()
    conn = get_conn()
    t = conn.execute("SELECT password FROM tenants WHERE tenant_id=?",
                     (tenant["tenant_id"],)).fetchone()
    if t["password"] != old:
        err("Current password is incorrect.")
        conn.close()
        go()
        return
    new1 = input("  New Password     : ").strip()
    new2 = input("  Confirm Password : ").strip()
    if not new1:
        err("Password cannot be empty.")
    elif new1 != new2:
        err("Passwords do not match.")
    else:
        conn.execute("UPDATE tenants SET password=? WHERE tenant_id=?",
                     (new1, tenant["tenant_id"]))
        conn.commit()
        ok("Password changed successfully! ✅")
    conn.close()
    go()
