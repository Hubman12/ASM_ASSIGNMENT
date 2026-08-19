import os
import tempfile
from datetime import date
from fastapi.testclient import TestClient

# Tests target the live app and its seeded database.
from app.main import app

client = TestClient(app)

def test_unknown_line_returns_404():
    r = client.get("/api/lines/999/kpis")
    assert r.status_code == 404

def test_invalid_post_returns_422():
    r = client.post("/api/lines/1/downtime-log", json={
        "reason": "",
        "start_time": "10:00",
        "duration_minutes": -4
    })
    assert r.status_code == 422

def test_successful_post_logging():
    r = client.post("/api/lines/1/downtime-log", json={
        "reason": "Test maintenance",
        "start_time": "10:30",
        "duration_minutes": 5
    })
    assert r.status_code == 201
    assert r.json()["reason"] == "Test maintenance"

def test_shift_boundary_filtering():
    r = client.get("/api/lines/2/downtime-log?shift=Night")
    assert r.status_code == 200
    assert all(x["shift"] == "Night" for x in r.json())

def test_lines_endpoint():
    r = client.get("/api/lines")
    assert r.status_code == 200
    assert len(r.json()) == 3


def test_live_tick_updates_readings():
    r = client.post("/api/live-tick")
    assert r.status_code == 200
    assert "updated_at" in r.json()

def test_kpi_has_oee_components():
    r = client.get("/api/lines/1/kpis")
    assert r.status_code == 200
    data = r.json()
    assert all(k in data for k in ["availability", "performance", "quality", "oee"])
    assert 0 <= data["oee"] <= 100


def test_night_shift_crosses_midnight():
    r = client.post("/api/lines/1/downtime-log", json={
        "event_date": "2026-08-08",
        "reason": "Night sensor reset",
        "start_time": "02:15",
        "duration_minutes": 3
    })
    assert r.status_code == 201
    data = r.json()
    assert data["shift"] == "Night"

def test_kpi_exposes_downtime_event_shape():
    r = client.get("/api/lines/2/kpis")
    assert r.status_code == 200
    data = r.json()
    assert "downtime_events" in data
    assert "micro_stops" in data
    assert "longest_downtime_minutes" in data

def test_production_history_has_gap_flags():
    r = client.get("/api/lines/3/production-history?date=2026-08-08")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 24
    assert all("gap" in row for row in rows)
