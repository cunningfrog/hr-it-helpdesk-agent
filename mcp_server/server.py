"""HR database MCP server.

Exposes typed, read-mostly tools over the Postgres HR database to any MCP client.
It connects with a least-privilege role (MCP_DATABASE_URL) that can only read
PII-free views, so even a fully compromised agent cannot pull salaries, PAN or
bank details through this server.

Run:
    python -m mcp_server.server                                   # stdio (spawned by the agent)
    python -m mcp_server.server --transport streamable-http       # HTTP on :8001/mcp
"""

from __future__ import annotations

import argparse
import os
import re
from datetime import date
from decimal import Decimal
from typing import Any, Literal

import psycopg
from psycopg.rows import dict_row
from mcp.server.fastmcp import FastMCP

DB_URL = os.environ.get("MCP_DATABASE_URL", "postgresql://helpdesk_mcp:mcp_readonly_pw@localhost:5432/helpdesk")
EMPLOYEE_ID = re.compile(r"^E\d{3}$")

mcp = FastMCP(
    "northwind-hr-db",
    instructions="Read access to the Northwind Labs HR database (employees, leave, IT assets) and a mock ticketing system.",
    host=os.environ.get("MCP_HOST", "127.0.0.1"),
    port=int(os.environ.get("MCP_PORT", "8001")),
    log_level=os.environ.get("MCP_LOG_LEVEL", "WARNING"),
)


def _clean(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value) if value % 1 else int(value)
    if isinstance(value, date):
        return value.isoformat()
    return value


def _query(sql: str, params: tuple = (), *, write: bool = False) -> list[dict]:
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn:
        if not write:
            conn.read_only = True
        rows = conn.execute(sql, params).fetchall()
        if write:
            conn.commit()
    return [{k: _clean(v) for k, v in r.items()} for r in rows]


def _check_id(employee_id: str) -> str:
    employee_id = employee_id.strip().upper()
    if not EMPLOYEE_ID.match(employee_id):
        raise ValueError("employee_id must look like E102 (letter E followed by 3 digits)")
    return employee_id


def _require_employee(employee_id: str) -> dict:
    rows = _query("SELECT * FROM hr.v_employee_directory WHERE employee_id = %s", (employee_id,))
    if not rows:
        raise ValueError(f"No employee found with ID {employee_id}")
    return rows[0]


@mcp.tool()
def get_employee_profile(employee_id: str) -> dict:
    """Get an employee's directory profile: name, department, job title, manager, location,
    joining date and status. Use for questions like "who is E104's manager?"."""
    return _require_employee(_check_id(employee_id))


@mcp.tool()
def find_employee(name: str) -> list[dict]:
    """Find employees by (part of) their name. Returns employee IDs, names, departments and titles."""
    return _query(
        "SELECT employee_id, full_name, department, job_title FROM hr.v_employee_directory"
        " WHERE full_name ILIKE %s ORDER BY employee_id LIMIT 10",
        (f"%{name.strip()}%",),
    )


@mcp.tool()
def get_leave_balance(employee_id: str, leave_year: int | None = None) -> dict:
    """Get an employee's leave balance per leave type (entitled, carried in, used, remaining),
    the total remaining days, pending requests and how much leave can carry forward to next year. Use for "how many leave days does E102 have left?".
    leave_year defaults to the latest year on record."""
    employee_id = _check_id(employee_id)
    emp = _require_employee(employee_id)
    if leave_year is None:
        latest = _query("SELECT max(leave_year) AS y FROM hr.v_leave_balance WHERE employee_id = %s", (employee_id,))
        leave_year = latest[0]["y"] if latest and latest[0]["y"] else date.today().year
    rows = _query(
        "SELECT b.leave_type, b.leave_type_name, b.entitled,"
        " b.carried_forward AS carried_in_from_previous_year, b.used, b.remaining,"
        " t.carry_forward_max"
        " FROM hr.v_leave_balance b JOIN hr.leave_types t ON t.code = b.leave_type"
        " WHERE b.employee_id = %s AND b.leave_year = %s ORDER BY b.leave_type",
        (employee_id, leave_year),
    )
    pending = _query(
        "SELECT leave_type, start_date, end_date, days FROM hr.leave_requests"
        " WHERE employee_id = %s AND status = 'Pending' ORDER BY start_date",
        (employee_id,),
    )
    total = sum(Decimal(str(r["remaining"])) for r in rows)
    pending_days = sum(Decimal(str(p["days"])) for p in pending)
    pending_by_type: dict[str, Decimal] = {}
    for p in pending:
        pending_by_type[p["leave_type"]] = pending_by_type.get(p["leave_type"], Decimal(0)) + Decimal(str(p["days"]))
    carry_forward = {}
    for r in rows:
        cap = Decimal(str(r.pop("carry_forward_max") or 0))
        left = Decimal(str(r["remaining"])) - pending_by_type.get(r["leave_type"], Decimal(0))
        r["remaining_if_pending_approved"] = _clean(left)
        if cap > 0:
            carry_forward[r["leave_type"]] = {
                "if_pending_rejected": _clean(min(Decimal(str(r["remaining"])), cap)),
                "if_pending_approved": _clean(max(min(left, cap), Decimal(0))),
                "max_accumulated_balance": _clean(cap),
            }
    return {
        "employee_id": employee_id,
        "employee_name": emp["full_name"],
        "leave_year": leave_year,
        "balances": rows,
        "total_remaining_days": _clean(total),
        "note": "remaining already excludes approved leave; pending requests below are NOT yet deducted",
        "pending_requests": pending,
        "total_pending_days": _clean(pending_days),
        "can_carry_forward_to_next_year": carry_forward,
        "carry_forward_note": "carried_in_from_previous_year is what came IN this year; "
        "can_carry_forward_to_next_year is what can move OUT to next year (policy cap applied)",
    }


@mcp.tool()
def list_leave_requests(
    employee_id: str, status: Literal["Pending", "Approved", "Rejected", "Cancelled"] | None = None
) -> list[dict]:
    """List an employee's leave requests, optionally filtered by status."""
    employee_id = _check_id(employee_id)
    _require_employee(employee_id)
    sql = (
        "SELECT request_id, leave_type, start_date, end_date, days, status, reason"
        " FROM hr.leave_requests WHERE employee_id = %s"
    )
    params: tuple = (employee_id,)
    if status:
        sql += " AND status = %s"
        params += (status,)
    return _query(sql + " ORDER BY start_date DESC", params)


@mcp.tool()
def get_assigned_assets(employee_id: str) -> list[dict]:
    """List IT assets (laptops, monitors) assigned to an employee, with model, asset tag and warranty date."""
    employee_id = _check_id(employee_id)
    _require_employee(employee_id)
    return _query(
        "SELECT asset_tag, asset_type, model, serial_number, assigned_on, warranty_until"
        " FROM hr.it_assets WHERE employee_id = %s ORDER BY asset_tag",
        (employee_id,),
    )


@mcp.tool()
def list_tickets(employee_id: str) -> list[dict]:
    """List helpdesk tickets raised by or for an employee."""
    employee_id = _check_id(employee_id)
    return _query(
        "SELECT ticket_ref, category, priority, summary, status, created_at::text AS created_at"
        " FROM helpdesk.tickets WHERE employee_id = %s ORDER BY ticket_id DESC",
        (employee_id,),
    )


@mcp.tool()
def create_ticket(
    employee_id: str,
    category: Literal["IT", "HR"],
    priority: Literal["P1", "P2", "P3", "P4"],
    summary: str,
    description: str = "",
) -> dict:
    """Create a helpdesk ticket (mock ticketing system) for an employee.
    Priorities follow the IT SLA: P1 critical (security incident, lost/stolen laptop),
    P2 high (cannot work at all), P3 medium (partial impact, broken peripheral), P4 low (questions/requests)."""
    employee_id = _check_id(employee_id)
    _require_employee(employee_id)
    summary = summary.strip()[:200]
    if not summary:
        raise ValueError("summary is required")
    row = _query(
        "INSERT INTO helpdesk.tickets (employee_id, category, priority, summary, description)"
        " VALUES (%s, %s, %s, %s, %s) RETURNING ticket_ref, status, created_at::text AS created_at",
        (employee_id, category, priority, summary, description.strip()[:2000]),
        write=True,
    )[0]
    return {"ticket_ref": row["ticket_ref"], "status": row["status"], "employee_id": employee_id,
            "category": category, "priority": priority, "summary": summary, "created_at": row["created_at"]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["stdio", "streamable-http", "sse"], default="stdio")
    args = parser.parse_args()
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
