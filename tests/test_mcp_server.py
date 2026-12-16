"""Integration tests for the MCP server tools. Need the seeded Postgres (docker compose up db)."""

import os

import psycopg
import pytest

from mcp_server import server

pytestmark = pytest.mark.skipif(
    os.environ.get("SKIP_DB_TESTS") == "1", reason="database not available"
)


@pytest.fixture(scope="module", autouse=True)
def _db_available():
    try:
        psycopg.connect(server.DB_URL, connect_timeout=3).close()
    except Exception:
        pytest.skip("Postgres not reachable")


def test_leave_balance_e102():
    r = server.get_leave_balance("E102")
    assert r["employee_name"] == "Rahul Verma"
    assert r["total_remaining_days"] == 25
    assert {b["leave_type"]: b["remaining"] for b in r["balances"]} == {"CL": 3, "EL": 13, "SL": 9}
    assert r["total_pending_days"] == 6


def test_invalid_id_rejected():
    with pytest.raises(ValueError):
        server.get_leave_balance("102; drop table")


def test_profile_has_no_pii():
    r = server.get_employee_profile("e104")
    assert r["manager_name"] == "Ananya Iyer"
    assert not {"pan_number", "bank_account", "personal_phone", "annual_salary_inr"} & r.keys()


def test_mcp_role_cannot_read_pii_table():
    with psycopg.connect(server.DB_URL) as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute("SELECT pan_number FROM hr.employees")


def test_create_ticket_roundtrip():
    t = server.create_ticket("E110", "IT", "P3", "Test ticket from pytest")
    assert t["ticket_ref"].startswith("TCK-")
    assert any(x["ticket_ref"] == t["ticket_ref"] for x in server.list_tickets("E110"))


def test_leave_balance_carry_forward():
    r = server.get_leave_balance("E105")
    el = next(b for b in r["balances"] if b["leave_type"] == "EL")
    assert el["carried_in_from_previous_year"] == 10
    assert el["remaining"] == 16
    assert el["remaining_if_pending_approved"] == 12
    assert r["can_carry_forward_to_next_year"]["EL"] == {
        "if_pending_rejected": 16,
        "if_pending_approved": 12,
        "max_accumulated_balance": 30,
    }
    assert "SL" not in r["can_carry_forward_to_next_year"]
