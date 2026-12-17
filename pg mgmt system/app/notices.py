"""
app/notices.py
Admin — post, view, and delete PG notices.
"""

from .database import get_conn
from .utils import (
    header, ok, err, info, go,
    ask, ask_choice, confirm,
    today, bold, cyan, yellow, red, green, dim
)


def notices_menu():
    while True:
        header("📢  NOTICES & ANNOUNCEMENTS")
        print("  1.  View All Notices")
        print("  2.  Post New Notice")
        print("  3.  Delete Notice")
        print("  0.  Back")
        c = input("\n  Choose: ").strip()
        if   c == "1": _view()
        elif c == "2": _post()
        elif c == "3": _delete()
        elif c == "0": break
        else: err("Invalid option.")


def _view():
    header("ALL NOTICES")
    conn = get_conn()
    rows = conn.execute("SELECT * FROM notices ORDER BY created_on DESC").fetchall()
    conn.close()
    if not rows:
        info("No notices at the moment.")
        go()
        return
    cat_col = {"Rent": yellow, "Rules": red, "Event": green, "General": cyan}
    for r in rows:
        col = cat_col.get(r["category"], cyan)
        print(f"\n  {cyan('━'*50)}")
        print(f"  [{r['notice_id']}]  {bold(r['title'])}")
        print(f"  {col('['+r['category']+']')}   {dim(r['created_on'])}")
        print(f"  {r['message']}")
    print(f"\n  {cyan('━'*50)}")
    go()


def _post():
    header("POST NEW NOTICE")
    title   = ask("Notice Title")
    message = ask("Message / Body")
    cat     = ask_choice("Category", ["General","Rent","Rules","Event"])
    conn = get_conn()
    conn.execute(
        "INSERT INTO notices (title,message,created_on,category) VALUES (?,?,?,?)",
        (title, message, today(), cat)
    )
    conn.commit()
    conn.close()
    ok(f"Notice '{title}' posted successfully!")
    go()


def _delete():
    header("DELETE NOTICE")
    nid = input("  Notice ID to delete: ").strip()
    conn = get_conn()
    n = conn.execute("SELECT title FROM notices WHERE notice_id=?", (nid,)).fetchone()
    if not n:
        err("Notice not found.")
        conn.close()
        go()
        return
    if confirm(f"Delete '{n['title']}'?"):
        conn.execute("DELETE FROM notices WHERE notice_id=?", (nid,))
        conn.commit()
        ok("Notice deleted.")
    else:
        info("Cancelled.")
    conn.close()
    go()
