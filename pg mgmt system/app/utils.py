"""
app/utils.py
Shared helpers: colours, tables, input prompts, formatters.
"""

from datetime import date


# ── Colours ───────────────────────────────────────────────────────────────────
R  = "\033[0m"
B  = "\033[1m"
RD = "\033[91m"
GR = "\033[92m"
YL = "\033[93m"
BL = "\033[94m"
CY = "\033[96m"
DM = "\033[2m"

def bold(t):    return f"{B}{t}{R}"
def red(t):     return f"{RD}{t}{R}"
def green(t):   return f"{GR}{t}{R}"
def yellow(t):  return f"{YL}{t}{R}"
def blue(t):    return f"{BL}{t}{R}"
def cyan(t):    return f"{CY}{t}{R}"
def dim(t):     return f"{DM}{t}{R}"


# ── Print Helpers ─────────────────────────────────────────────────────────────
def header(title):
    print(f"\n{cyan('─'*52)}")
    print(f"{cyan('  ')}{bold(title)}")
    print(cyan('─'*52))

def sub(title):
    print(f"\n  {yellow('▶')} {bold(title)}")
    print(dim("  " + "─"*43))

def ok(msg):    print(f"\n  {green('✔')}  {msg}")
def err(msg):   print(f"\n  {red('✘')}  {msg}")
def info(msg):  print(f"\n  {cyan('ℹ')}  {msg}")
def warn(msg):  print(f"\n  {yellow('⚠')}  {msg}")

def go():
    input(dim("\n  Press Enter to continue..."))


# ── Table Printer ─────────────────────────────────────────────────────────────
def table(headers, rows, widths):
    if not rows:
        print(dim("    (no records found)"))
        return
    sep = "  +" + "+".join("-"*(w+2) for w in widths) + "+"
    fmt = "  |" + "|".join(f" {{:<{w}}} " for w in widths) + "|"
    print(sep)
    print(fmt.format(*[bold(h) for h in headers]))
    print(sep)
    for r in rows:
        cells = [str(v) if v is not None else "—" for v in r]
        print(fmt.format(*cells))
    print(sep)
    print(dim(f"    {len(rows)} record(s)"))


# ── Input Helpers ─────────────────────────────────────────────────────────────
def ask(label, req=True, default=None):
    sfx = f" [{default}]" if default else (" *" if req else " (optional)")
    while True:
        v = input(f"  {label}{sfx}: ").strip()
        if not v and default: return default
        if not v and req:
            err("This field is required.")
            continue
        return v

def ask_choice(label, options):
    print(f"  {label}:")
    for i, o in enumerate(options, 1):
        print(f"    {i}. {o}")
    while True:
        r = input("  Choose [number]: ").strip()
        if r.isdigit() and 1 <= int(r) <= len(options):
            return options[int(r)-1]
        err(f"Enter a number between 1 and {len(options)}.")

def ask_int(label, mn=None, mx=None):
    while True:
        v = input(f"  {label}: ").strip()
        if v.isdigit():
            n = int(v)
            if mn is not None and n < mn: err(f"Min is {mn}."); continue
            if mx is not None and n > mx: err(f"Max is {mx}."); continue
            return n
        err("Enter a valid number.")

def ask_float(label):
    while True:
        v = input(f"  {label}: ").strip()
        try: return float(v)
        except: err("Enter a valid amount.")

def confirm(q):
    return input(f"  {q} (y/n): ").strip().lower() == "y"


# ── Formatters ────────────────────────────────────────────────────────────────
def inr(v):
    return f"₹{float(v):,.0f}" if v is not None else "—"

def sc(s):
    """Status colour"""
    m = {
        "Paid": GR, "Overdue": RD, "Pending": YL,
        "Occupied": GR, "Vacant": RD, "Maintenance": YL,
        "Active": GR, "Inactive": DM,
        "Open": RD, "In-Progress": YL, "Resolved": GR,
        "High": RD, "Medium": YL, "Low": GR,
    }
    return f"{m.get(s,'')}{s}{R}"

def today():
    return date.today().isoformat()

def month_now():
    return date.today().strftime("%B %Y")
