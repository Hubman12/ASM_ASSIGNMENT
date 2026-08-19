from datetime import date, datetime, timedelta
from io import StringIO
import csv
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy import and_
from sqlalchemy.orm import Session
from .database import Base, engine, get_db, SessionLocal
from .models import Line, ProductionLog, DowntimeLog
from .schemas import DowntimeCreate, DowntimeOut
from .seed import seed_database, get_shift

Base.metadata.create_all(bind=engine)

# Lightweight migration for existing SQLite databases.
from sqlalchemy import inspect, text
with engine.begin() as conn:
    columns = {c["name"] for c in inspect(engine).get_columns("downtime_logs")}
    if "shift_date" not in columns:
        conn.execute(text("ALTER TABLE downtime_logs ADD COLUMN shift_date DATE"))

with SessionLocal() as db:
    seed_database(db)

app = FastAPI(title="LinePulse Production API", version="1.0.0")
BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_line(db, line_id: int):
    line = db.query(Line).filter(Line.id == line_id).first()
    if not line:
        raise HTTPException(status_code=404, detail="line_id not found")
    return line

@app.get("/")
def root():
    return FileResponse("app/static/index.html")


def calculate_oee(line, production_rows, downtime_minutes, period_minutes):
    """Calculate OEE from availability, performance and quality."""
    if not production_rows:
        return {"availability": 0, "performance": 0, "quality": 0, "oee": 0}

    availability = max(0.0, min(1.0, (period_minutes - downtime_minutes) / period_minutes))
    quality = max(
        0.0,
        min(1.0, 1 - (sum(x.scrap_rate for x in production_rows) / len(production_rows) / 100)),
    )

    expected = max(1.0, line.target_output * (period_minutes / 1440))
    raw_performance = sum(x.output for x in production_rows) / expected
    performance = max(0.0, min(1.0, raw_performance / max(availability, 0.05)))
    oee = availability * performance * quality

    return {
        "availability": round(availability * 100, 1),
        "performance": round(performance * 100, 1),
        "quality": round(quality * 100, 1),
        "oee": round(oee * 100, 1),
    }


def selected_period_minutes(shift):
    return {"Morning": 480, "Afternoon": 480, "Night": 480}.get(shift, 1440)


def shift_window(shift_date, shift):
    """Return the exact datetime window for a shift start date."""
    start_hour = {"Morning": 7, "Afternoon": 15, "Night": 23}[shift]
    end_hour = {"Morning": 15, "Afternoon": 23, "Night": 7}[shift]
    start = datetime.combine(shift_date, datetime.min.time()).replace(hour=start_hour)
    end = datetime.combine(shift_date, datetime.min.time()).replace(hour=end_hour)
    if shift == "Night":
        end += timedelta(days=1)
    return start, end


def shift_for_datetime(ts):
    """Return shift name and shift-start date, including cross-midnight Night."""
    if 7 <= ts.hour < 15:
        return "Morning", ts.date()
    if 15 <= ts.hour < 23:
        return "Afternoon", ts.date()
    return "Night", ts.date() if ts.hour >= 23 else ts.date() - timedelta(days=1)


@app.post("/api/live-tick")
def live_tick(db: Session = Depends(get_db)):
    """Persist at most one simulated production reading per line per minute.

    The frontend may poll this endpoint several times while the dashboard is open.
    Do not create duplicate readings for the same minute, otherwise KPI totals grow
    every few seconds and the dashboard appears to change unrealistically fast.
    """
    now = datetime.now().replace(second=0, microsecond=0)
    lines = db.query(Line).order_by(Line.id).all()

    created = 0

    for line in lines:
        existing = (
            db.query(ProductionLog)
            .filter(
                ProductionLog.line_id == line.id,
                ProductionLog.recorded_at == now,
            )
            .first()
        )

        if existing:
            continue

        phase = (now.minute * 3 + now.hour * 7 + line.id * 13) % 19

        if line.status == "Running":
            factor = 0.88 + phase / 100
            output = max(1, int((line.target_output / 24) * factor))
        elif line.status == "Idle":
            output = max(0, int((line.target_output / 24) * 0.15))
        else:
            output = 0

        base_oee = {"Running": 90, "Idle": 58, "Down": 30}[line.status]
        oee = max(10.0, min(97.0, base_oee + (phase - 9) * 0.65))
        scrap = round(max(0.5, 1.2 + ((phase + line.id) % 8) * 0.12), 2)

        db.add(ProductionLog(
            line_id=line.id,
            recorded_at=now,
            output=output,
            oee=oee,
            scrap_rate=scrap,
        ))
        created += 1

        # Keep the simulated state deterministic instead of changing it on every request.
        if line.id == 2 and now.minute % 4 == 0:
            line.status = "Running"
        elif line.id == 3 and now.minute % 6 == 0:
            line.status = "Running"

    db.commit()

    return {
        "updated_at": now.isoformat(),
        "created_readings": created,
        "message": "Live production readings updated" if created else "Current minute already recorded",
    }

@app.get("/api/lines")
def list_lines(db: Session = Depends(get_db)):
    lines = db.query(Line).order_by(Line.id).all()
    result = []
    for line in lines:
        latest = db.query(ProductionLog).filter(
            ProductionLog.line_id == line.id
        ).order_by(ProductionLog.recorded_at.desc()).first()
        logs = db.query(DowntimeLog).filter(DowntimeLog.line_id == line.id).all()
        total_down = sum(x.duration_minutes for x in logs)
        micro_count = sum(1 for x in logs if x.duration_minutes <= 5)
        recent = logs[-1] if logs else None
        result.append({
            "id": line.id, "name": line.name, "area": line.area, "status": line.status,
            "oee": latest.oee if latest else 0,
            "output": latest.output * 12 if latest else 0,
            "target_output": line.target_output,
            "downtime_minutes": total_down,
            "downtime_events": len(logs),
            "micro_stops": micro_count,
            "headline": recent.reason if recent else "No active issues"
        })
    return result

@app.get("/api/lines/{line_id}/kpis")
def line_kpis(
    line_id: int,
    date: date | None = Query(default=None),
    shift: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    line = get_line(db, line_id)
    allowed = {"Morning", "Afternoon", "Night"}
    if shift and shift not in allowed:
        raise HTTPException(status_code=422, detail="Invalid shift")

    q = db.query(ProductionLog).filter(ProductionLog.line_id == line_id)
    if date and shift:
        start_dt, end_dt = shift_window(date, shift)
        q = q.filter(and_(ProductionLog.recorded_at >= start_dt, ProductionLog.recorded_at < end_dt))
    elif date:
        start_dt = datetime.combine(date, datetime.min.time())
        end_dt = start_dt + timedelta(days=1)
        q = q.filter(and_(ProductionLog.recorded_at >= start_dt, ProductionLog.recorded_at < end_dt))

    rows = q.order_by(ProductionLog.recorded_at).all()
    dq = db.query(DowntimeLog).filter(DowntimeLog.line_id == line_id)
    if date and shift:
        dq = dq.filter(DowntimeLog.shift_date == date, DowntimeLog.shift == shift)
    elif date:
        dq = dq.filter(DowntimeLog.date == date)
    elif shift:
        dq = dq.filter(DowntimeLog.shift == shift)
    downtime_rows = dq.all()

    downtime = sum(x.duration_minutes for x in downtime_rows)
    event_count = len(downtime_rows)
    micro_count = sum(1 for x in downtime_rows if x.duration_minutes <= 5)
    avg_event = round(downtime / event_count, 1) if event_count else 0
    longest_event = max((x.duration_minutes for x in downtime_rows), default=0)

    if not rows:
        return {"line_id": line.id, "line": line.name, "oee": 0,
                "availability": 0, "performance": 0, "quality": 0,
                "output": 0, "scrap_rate": 0, "downtime_minutes": downtime,
                "downtime_events": event_count, "micro_stops": micro_count,
                "avg_downtime_minutes": avg_event, "longest_downtime_minutes": longest_event}

    output = sum(x.output for x in rows)
    scrap = round(sum(x.scrap_rate for x in rows) / len(rows), 2)
    calc = calculate_oee(line, rows, downtime, selected_period_minutes(shift))

    return {
        "line_id": line.id, "line": line.name, "oee": calc["oee"],
        "availability": calc["availability"], "performance": calc["performance"],
        "quality": calc["quality"], "output": output,
        "target_output": line.target_output, "scrap_rate": scrap,
        "downtime_minutes": downtime, "downtime_events": event_count,
        "micro_stops": micro_count, "avg_downtime_minutes": avg_event,
        "longest_downtime_minutes": longest_event
    }

@app.get("/api/lines/{line_id}/production-history")
def production_history(
    line_id: int,
    date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    get_line(db, line_id)
    q = db.query(ProductionLog).filter(ProductionLog.line_id == line_id)
    if date:
        start_dt = datetime.combine(date, datetime.min.time())
        end_dt = start_dt + timedelta(days=1)
        q = q.filter(and_(ProductionLog.recorded_at >= start_dt, ProductionLog.recorded_at < end_dt))
        rows = q.order_by(ProductionLog.recorded_at).all()
        by_hour = {x.recorded_at.replace(minute=0, second=0, microsecond=0): x for x in rows}
        result = []
        for h in range(24):
            ts = start_dt + timedelta(hours=h)
            x = by_hour.get(ts)
            result.append({
                "timestamp": ts.isoformat(),
                "output": x.output if x else None,
                "oee": x.oee if x else None,
                "scrap_rate": x.scrap_rate if x else None,
                "gap": x is None
            })
        return result

    rows = q.order_by(ProductionLog.recorded_at).all()
    return [{"timestamp": x.recorded_at.isoformat(), "output": x.output,
             "oee": x.oee, "scrap_rate": x.scrap_rate, "gap": False} for x in rows]

@app.get("/api/lines/{line_id}/downtime-log", response_model=list[DowntimeOut])
def downtime_log(
    line_id: int,
    date: date | None = Query(default=None),
    shift: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    get_line(db, line_id)
    if shift and shift not in {"Morning", "Afternoon", "Night"}:
        raise HTTPException(status_code=422, detail="Invalid shift")
    q = db.query(DowntimeLog).filter(DowntimeLog.line_id == line_id)
    if date and shift:
        q = q.filter(DowntimeLog.shift_date == date, DowntimeLog.shift == shift)
    elif date:
        q = q.filter(DowntimeLog.date == date)
    elif shift:
        q = q.filter(DowntimeLog.shift == shift)
    return q.order_by(DowntimeLog.id.desc()).all()

@app.post("/api/lines/{line_id}/downtime-log", response_model=DowntimeOut, status_code=201)
def create_downtime(line_id: int, payload: DowntimeCreate, db: Session = Depends(get_db)):
    get_line(db, line_id)
    event_date = payload.event_date or date.today()
    hour = int(payload.start_time[:2])
    minute = int(payload.start_time[3:5])
    event_dt = datetime.combine(event_date, datetime.min.time()).replace(hour=hour, minute=minute)
    shift, shift_date = shift_for_datetime(event_dt)

    item = DowntimeLog(
        line_id=line_id, date=event_date, shift_date=shift_date,
        reason=payload.reason, start_time=payload.start_time,
        duration_minutes=payload.duration_minutes, shift=shift,
        status="Resolved", notes=payload.notes
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@app.get("/api/lines/{line_id}/downtime-log/export")
def export_downtime(
    line_id: int,
    date: date | None = Query(default=None),
    shift: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    line = get_line(db, line_id)
    q = db.query(DowntimeLog).filter(DowntimeLog.line_id == line_id)
    if date and shift:
        q = q.filter(DowntimeLog.shift_date == date, DowntimeLog.shift == shift)
    elif date:
        q = q.filter(DowntimeLog.date == date)
    elif shift:
        q = q.filter(DowntimeLog.shift == shift)
    rows = q.order_by(DowntimeLog.id.desc()).all()

    out = StringIO()
    writer = csv.writer(out)
    writer.writerow(["Date","Line","Reason","Start Time","Duration (min)","Shift","Status"])
    for x in rows:
        writer.writerow([x.date, line.name, x.reason, x.start_time, x.duration_minutes, x.shift, x.status])
    out.seek(0)
    return StreamingResponse(
        iter([out.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{line.name.replace(" ","-").lower()}-downtime.csv"'}
    )
