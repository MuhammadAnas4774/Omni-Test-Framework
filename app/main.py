"""KitDesk web application: campus lab-kit checkout and request desk."""

from __future__ import annotations

import json
import re
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db import get_connection, init_db, reset_db

BASE_DIR = Path(__file__).resolve().parent
ROLL_PATTERN = re.compile(r"^\d{2}[A-Z]-\d{4}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SESSION_COOKIE = "kitdesk_session"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and baseline data on server boot."""
    init_db()
    yield


app = FastAPI(title="KitDesk", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _get_session_and_user(request: Request) -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, int]]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None, None, {}

    conn = get_connection()
    try:
        sess = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
        if not sess:
            return None, None, {}
        user = conn.execute(
            "SELECT id, email, full_name, roll_number, role, is_locked FROM users WHERE email = ?",
            (sess["user_email"],),
        ).fetchone()
        if not user:
            return None, None, {}
        try:
            tray = json.loads(sess["tray_json"] or "{}")
            if not isinstance(tray, dict):
                tray = {}
        except json.JSONDecodeError:
            tray = {}
        clean_tray = {str(k): int(v) for k, v in tray.items() if int(v) > 0}
        return dict(sess), dict(user), clean_tray
    finally:
        conn.close()


def _save_tray(token: str, tray: dict[str, int]) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE sessions SET tray_json = ? WHERE token = ?",
            (json.dumps(tray), token),
        )
        conn.commit()
    finally:
        conn.close()


def _tray_count(tray: dict[str, int]) -> int:
    return sum(tray.values())


def _base_context(request: Request, user: dict[str, Any] | None, tray: dict[str, int], page_name: str) -> dict[str, Any]:
    return {
        "request": request,
        "user": user,
        "tray": tray,
        "tray_count": _tray_count(tray),
        "page_name": page_name,
    }


@app.get("/api/health")
def api_health() -> JSONResponse:
    """Health check endpoint for automated runner readiness probes."""
    init_db()
    conn = get_connection()
    try:
        count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        return JSONResponse({"status": "ok", "items_count": count})
    finally:
        conn.close()


@app.post("/api/reset")
def api_reset() -> JSONResponse:
    """Reset application database to seeded baseline for deterministic UI tests."""
    payload = reset_db()
    return JSONResponse(payload)


@app.get("/api/items")
def api_items(q: str = "", category: str = "All") -> JSONResponse:
    """Return filtered catalog items in JSON format."""
    conn = get_connection()
    try:
        rows = _query_items(conn, q=q, category=category, in_stock_only=False, sort_by="name_asc")
        return JSONResponse({"items": [dict(r) for r in rows]})
    finally:
        conn.close()


@app.get("/api/orders")
def api_orders(roll_number: str = "") -> JSONResponse:
    """Return checkout orders and custom requests for verification."""
    conn = get_connection()
    try:
        if roll_number:
            orders = conn.execute(
                "SELECT * FROM orders WHERE roll_number = ? ORDER BY id DESC",
                (roll_number,),
            ).fetchall()
            reqs = conn.execute(
                "SELECT * FROM custom_requests WHERE roll_number = ? ORDER BY id DESC",
                (roll_number,),
            ).fetchall()
        else:
            orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
            reqs = conn.execute("SELECT * FROM custom_requests ORDER BY id DESC").fetchall()
        return JSONResponse(
            {
                "orders": [dict(r) for r in orders],
                "custom_requests": [dict(r) for r in reqs],
            }
        )
    finally:
        conn.close()


def _query_items(
    conn: Any,
    q: str,
    category: str,
    in_stock_only: bool,
    sort_by: str,
) -> list[Any]:
    sql = "SELECT * FROM items WHERE 1=1"
    params: list[Any] = []
    if q.strip():
        like = f"%{q.strip()}%"
        sql += " AND (name LIKE ? OR sku LIKE ? OR summary LIKE ?)"
        params.extend([like, like, like])
    if category and category != "All":
        sql += " AND category = ?"
        params.append(category)
    if in_stock_only:
        sql += " AND stock > 0"

    order_map = {
        "name_asc": "name ASC",
        "stock_desc": "stock DESC, name ASC",
        "deposit_asc": "deposit_pkr ASC, name ASC",
    }
    sql += f" ORDER BY {order_map.get(sort_by, 'name ASC')}"
    return conn.execute(sql, params).fetchall()


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next_url: str = "/catalog") -> HTMLResponse:
    """Render sign-in screen."""
    _, user, tray = _get_session_and_user(request)
    if user:
        return RedirectResponse(url="/catalog", status_code=303)
    ctx = _base_context(request, None, tray, "login")
    ctx.update({"error": "", "email_value": "", "next_url": next_url})
    return templates.TemplateResponse(request, "login.html", ctx)


@app.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next_url: str = Form("/catalog"),
) -> HTMLResponse:
    """Authenticate student or TA credentials and create a session cookie."""
    clean_email = email.strip().lower()
    ctx = _base_context(request, None, {}, "login")
    ctx.update({"email_value": email.strip(), "next_url": next_url})

    if not clean_email or not password:
        ctx["error"] = "Enter both your email and password."
        return templates.TemplateResponse(request, "login.html", ctx, status_code=400)

    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE lower(email) = ?", (clean_email,)).fetchone()
        if not row or row["password"] != password:
            ctx["error"] = "Incorrect email or password."
            return templates.TemplateResponse(request, "login.html", ctx, status_code=401)

        if row["is_locked"]:
            ctx["error"] = "This account is on hold at the lab counter. Contact the lab coordinator."
            return templates.TemplateResponse(request, "login.html", ctx, status_code=403)

        token = secrets.token_urlsafe(24)
        conn.execute(
            "INSERT INTO sessions (token, user_email, tray_json, created_at) VALUES (?, ?, '{}', ?)",
            (token, row["email"], _now_iso()),
        )
        conn.commit()
    finally:
        conn.close()

    target = next_url if next_url.startswith("/") else "/catalog"
    response = RedirectResponse(url=target, status_code=303)
    response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax")
    return response


@app.post("/logout")
def logout_submit(request: Request) -> RedirectResponse:
    """Invalidate active session cookie and redirect to login."""
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        conn = get_connection()
        try:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
        finally:
            conn.close()
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE)
    return response


@app.get("/", response_class=HTMLResponse)
@app.get("/catalog", response_class=HTMLResponse)
def catalog_page(
    request: Request,
    q: str = "",
    category: str = "All",
    in_stock: str = "",
    sort: str = "name_asc",
    notice: str = "",
) -> HTMLResponse:
    """Display searchable lab kit inventory."""
    _, user, tray = _get_session_and_user(request)
    in_stock_only = in_stock.lower() in {"1", "true", "on", "yes"}
    conn = get_connection()
    try:
        items = _query_items(conn, q=q, category=category, in_stock_only=in_stock_only, sort_by=sort)
        cat_rows = conn.execute("SELECT DISTINCT category FROM items ORDER BY category ASC").fetchall()
        categories = ["All"] + [r["category"] for r in cat_rows]
    finally:
        conn.close()

    ctx = _base_context(request, user, tray, "catalog")
    ctx.update(
        {
            "items": [dict(item) for item in items],
            "categories": categories,
            "q": q,
            "selected_category": category,
            "in_stock": in_stock_only,
            "sort": sort,
            "notice": notice,
        }
    )
    return templates.TemplateResponse(request, "catalog.html", ctx)


@app.post("/tray/add")
def tray_add(
    request: Request,
    sku: str = Form(...),
    return_to: str = Form("/catalog"),
) -> RedirectResponse:
    """Add one unit of an in-stock kit to the active user's request tray."""
    sess, user, tray = _get_session_and_user(request)
    if not sess or not user:
        return RedirectResponse(url="/login?next_url=/catalog", status_code=303)

    conn = get_connection()
    try:
        item = conn.execute("SELECT * FROM items WHERE sku = ?", (sku,)).fetchone()
    finally:
        conn.close()

    if not item or item["stock"] <= 0:
        return RedirectResponse(url="/catalog?notice=Item+is+out+of+stock.", status_code=303)

    current_qty = tray.get(sku, 0)
    if current_qty < item["stock"]:
        tray[sku] = current_qty + 1
        _save_tray(sess["token"], tray)

    target = return_to if return_to.startswith("/") else "/catalog"
    sep = "&" if "?" in target else "?"
    return RedirectResponse(url=f"{target}{sep}notice=Added+{sku}+to+tray.", status_code=303)


@app.post("/tray/update")
def tray_update(
    request: Request,
    sku: str = Form(...),
    action: str = Form(...),
) -> RedirectResponse:
    """Increment, decrement, or remove a kit from the request tray."""
    sess, user, tray = _get_session_and_user(request)
    if not sess or not user:
        return RedirectResponse(url="/login?next_url=/checkout", status_code=303)

    conn = get_connection()
    try:
        item = conn.execute("SELECT * FROM items WHERE sku = ?", (sku,)).fetchone()
    finally:
        conn.close()

    if action == "remove":
        tray.pop(sku, None)
    elif action == "inc" and item:
        qty = tray.get(sku, 0)
        if qty < item["stock"]:
            tray[sku] = qty + 1
    elif action == "dec":
        qty = tray.get(sku, 0)
        if qty <= 1:
            tray.pop(sku, None)
        else:
            tray[sku] = qty - 1

    _save_tray(sess["token"], tray)
    return RedirectResponse(url="/checkout", status_code=303)


def _load_tray_details(tray: dict[str, int]) -> tuple[list[dict[str, Any]], int]:
    if not tray:
        return [], 0
    conn = get_connection()
    try:
        lines: list[dict[str, Any]] = []
        total = 0
        for sku, qty in tray.items():
            item = conn.execute("SELECT * FROM items WHERE sku = ?", (sku,)).fetchone()
            if item and qty > 0:
                subtotal = item["deposit_pkr"] * qty
                total += subtotal
                lines.append(
                    {
                        "sku": item["sku"],
                        "name": item["name"],
                        "category": item["category"],
                        "stock": item["stock"],
                        "deposit_pkr": item["deposit_pkr"],
                        "qty": qty,
                        "subtotal": subtotal,
                    }
                )
        return lines, total
    finally:
        conn.close()


@app.get("/checkout", response_class=HTMLResponse)
def checkout_page(request: Request) -> HTMLResponse:
    """Render request tray review and checkout form."""
    _, user, tray = _get_session_and_user(request)
    if not user:
        return RedirectResponse(url="/login?next_url=/checkout", status_code=303)

    lines, total = _load_tray_details(tray)
    ctx = _base_context(request, user, tray, "checkout")
    ctx.update(
        {
            "lines": lines,
            "total_deposit": total,
            "error": "",
            "receipt": None,
            "form_data": {
                "full_name": user["full_name"],
                "roll_number": user["roll_number"],
                "lab_room": "Embedded Systems Lab",
                "pickup_method": "counter",
                "notes": "",
            },
        }
    )
    return templates.TemplateResponse(request, "checkout.html", ctx)


@app.post("/checkout", response_class=HTMLResponse)
def checkout_submit(
    request: Request,
    full_name: str = Form(""),
    roll_number: str = Form(""),
    lab_room: str = Form("Embedded Systems Lab"),
    pickup_method: str = Form("counter"),
    notes: str = Form(""),
) -> HTMLResponse:
    """Validate pickup details, decrement stock, save checkout order, and render receipt."""
    sess, user, tray = _get_session_and_user(request)
    if not sess or not user:
        return RedirectResponse(url="/login?next_url=/checkout", status_code=303)

    lines, total = _load_tray_details(tray)
    form_data = {
        "full_name": full_name.strip(),
        "roll_number": roll_number.strip().upper(),
        "lab_room": lab_room.strip(),
        "pickup_method": pickup_method.strip(),
        "notes": notes.strip(),
    }

    error = ""
    if not lines:
        error = "Your request tray is empty. Add at least one kit before checking out."
    elif len(form_data["full_name"]) < 2:
        error = "Enter your full name."
    elif not ROLL_PATTERN.match(form_data["roll_number"]):
        error = "Roll number must match the format NNX-NNNN (example: 23F-3094)."
    elif pickup_method not in {"counter", "locker"}:
        error = "Choose a valid pickup method."

    if error:
        ctx = _base_context(request, user, tray, "checkout")
        ctx.update(
            {
                "lines": lines,
                "total_deposit": total,
                "error": error,
                "receipt": None,
                "form_data": form_data,
            }
        )
        return templates.TemplateResponse(request, "checkout.html", ctx, status_code=400)

    conn = get_connection()
    try:
        for line in lines:
            current = conn.execute("SELECT stock FROM items WHERE sku = ?", (line["sku"],)).fetchone()
            if not current or current["stock"] < line["qty"]:
                ctx = _base_context(request, user, tray, "checkout")
                ctx.update(
                    {
                        "lines": lines,
                        "total_deposit": total,
                        "error": f"Insufficient stock for {line['name']}.",
                        "receipt": None,
                        "form_data": form_data,
                    }
                )
                return templates.TemplateResponse(request, "checkout.html", ctx, status_code=409)

        for line in lines:
            conn.execute(
                "UPDATE items SET stock = stock - ? WHERE sku = ?",
                (line["qty"], line["sku"]),
            )

        next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 1001 FROM orders").fetchone()[0]
        order_code = f"KD-{next_num}"
        created_at = _now_iso()
        conn.execute(
            """
            INSERT INTO orders (
                order_code, user_email, full_name, roll_number, lab_room,
                pickup_method, notes, items_json, total_deposit, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Confirmed', ?)
            """,
            (
                order_code,
                user["email"],
                form_data["full_name"],
                form_data["roll_number"],
                form_data["lab_room"],
                form_data["pickup_method"],
                form_data["notes"],
                json.dumps(lines),
                total,
                created_at,
            ),
        )
        conn.execute("UPDATE sessions SET tray_json = '{}' WHERE token = ?", (sess["token"],))
        conn.commit()
    finally:
        conn.close()

    receipt = {
        "order_code": order_code,
        "full_name": form_data["full_name"],
        "roll_number": form_data["roll_number"],
        "lab_room": form_data["lab_room"],
        "pickup_method": form_data["pickup_method"],
        "lines": lines,
        "total_deposit": total,
        "created_at": created_at,
    }
    ctx = _base_context(request, user, {}, "checkout")
    ctx.update(
        {
            "lines": [],
            "total_deposit": 0,
            "error": "",
            "receipt": receipt,
            "form_data": form_data,
        }
    )
    return templates.TemplateResponse(request, "checkout.html", ctx)


@app.get("/request", response_class=HTMLResponse)
def request_form_page(request: Request) -> HTMLResponse:
    """Render custom hardware/print request submission form."""
    _, user, tray = _get_session_and_user(request)
    if not user:
        return RedirectResponse(url="/login?next_url=/request", status_code=303)

    ctx = _base_context(request, user, tray, "request")
    ctx.update(
        {
            "error": "",
            "success_ticket": None,
            "form_data": {
                "requester_name": user["full_name"],
                "contact_email": user["email"],
                "roll_number": user["roll_number"],
                "category": "New Component",
                "item_title": "",
                "quantity": "1",
                "priority": "Standard",
                "justification": "",
                "agree_policy": False,
            },
        }
    )
    return templates.TemplateResponse(request, "request_form.html", ctx)


@app.post("/request", response_class=HTMLResponse)
def request_form_submit(
    request: Request,
    requester_name: str = Form(""),
    contact_email: str = Form(""),
    roll_number: str = Form(""),
    category: str = Form("New Component"),
    item_title: str = Form(""),
    quantity: str = Form("1"),
    priority: str = Form("Standard"),
    justification: str = Form(""),
    agree_policy: str = Form(""),
) -> HTMLResponse:
    """Validate and persist a custom component or print request."""
    _, user, tray = _get_session_and_user(request)
    if not user:
        return RedirectResponse(url="/login?next_url=/request", status_code=303)

    clean_roll = roll_number.strip().upper()
    clean_email = contact_email.strip().lower()
    clean_title = item_title.strip()
    clean_just = justification.strip()
    agreed = agree_policy.lower() in {"on", "true", "1", "yes"}

    form_data = {
        "requester_name": requester_name.strip(),
        "contact_email": clean_email,
        "roll_number": clean_roll,
        "category": category.strip(),
        "item_title": clean_title,
        "quantity": quantity.strip(),
        "priority": priority.strip(),
        "justification": clean_just,
        "agree_policy": agreed,
    }

    error = ""
    try:
        qty_int = int(quantity)
    except ValueError:
        qty_int = -1

    if len(form_data["requester_name"]) < 2:
        error = "Enter your full name."
    elif not EMAIL_PATTERN.match(clean_email):
        error = "Enter a valid university email address."
    elif not ROLL_PATTERN.match(clean_roll):
        error = "Roll number must match NNX-NNNN (example: 23F-3094)."
    elif len(clean_title) < 3:
        error = "Item or print title must be at least 3 characters."
    elif qty_int < 1 or qty_int > 50:
        error = "Quantity must be between 1 and 50."
    elif len(clean_just) < 10:
        error = "Provide a brief justification of at least 10 characters."
    elif not agreed:
        error = "Confirm the lab return and safety policy before submitting."

    if error:
        ctx = _base_context(request, user, tray, "request")
        ctx.update({"error": error, "success_ticket": None, "form_data": form_data})
        return templates.TemplateResponse(request, "request_form.html", ctx, status_code=400)

    conn = get_connection()
    try:
        next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 2001 FROM custom_requests").fetchone()[0]
        ticket_code = f"CR-{next_num}"
        created_at = _now_iso()
        conn.execute(
            """
            INSERT INTO custom_requests (
                ticket_code, user_email, requester_name, contact_email, roll_number,
                category, item_title, quantity, priority, justification, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending Review', ?)
            """,
            (
                ticket_code,
                user["email"],
                form_data["requester_name"],
                clean_email,
                clean_roll,
                form_data["category"],
                clean_title,
                qty_int,
                form_data["priority"],
                clean_just,
                created_at,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    ticket = {
        "ticket_code": ticket_code,
        "item_title": clean_title,
        "quantity": qty_int,
        "priority": form_data["priority"],
        "roll_number": clean_roll,
        "created_at": created_at,
    }
    ctx = _base_context(request, user, tray, "request")
    ctx.update(
        {
            "error": "",
            "success_ticket": ticket,
            "form_data": {
                "requester_name": user["full_name"],
                "contact_email": user["email"],
                "roll_number": user["roll_number"],
                "category": "New Component",
                "item_title": "",
                "quantity": "1",
                "priority": "Standard",
                "justification": "",
                "agree_policy": False,
            },
        }
    )
    return templates.TemplateResponse(request, "request_form.html", ctx)


@app.get("/orders", response_class=HTMLResponse)
def orders_page(request: Request) -> HTMLResponse:
    """Show checkout orders and custom requests for the signed-in user (or all for TA)."""
    _, user, tray = _get_session_and_user(request)
    if not user:
        return RedirectResponse(url="/login?next_url=/orders", status_code=303)

    conn = get_connection()
    try:
        if user["role"] == "ta":
            orders_raw = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
            reqs_raw = conn.execute("SELECT * FROM custom_requests ORDER BY id DESC").fetchall()
        else:
            orders_raw = conn.execute(
                "SELECT * FROM orders WHERE user_email = ? ORDER BY id DESC",
                (user["email"],),
            ).fetchall()
            reqs_raw = conn.execute(
                "SELECT * FROM custom_requests WHERE user_email = ? ORDER BY id DESC",
                (user["email"],),
            ).fetchall()
    finally:
        conn.close()

    orders = []
    for row in orders_raw:
        entry = dict(row)
        entry["line_items"] = json.loads(entry["items_json"])
        orders.append(entry)

    ctx = _base_context(request, user, tray, "orders")
    ctx.update({"orders": orders, "custom_requests": [dict(r) for r in reqs_raw]})
    return templates.TemplateResponse(request, "orders.html", ctx)
