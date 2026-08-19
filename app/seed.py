from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from .models import Line, ProductionLog, DowntimeLog


def get_shift(hour):
    if 7 <= hour < 15:
        return "Morning"
    if 15 <= hour < 23:
        return "Afternoon"
    return "Night"


def shift_start_date(event_date, start_time):
    hour = int(start_time[:2])
    return event_date if hour >= 7 else event_date - timedelta(days=1)


def seed_database(db: Session):
    if db.query(Line).count():
        return

    lines = [
        Line(name="Line A", area="Assembly · A-01", status="Running", target_output=5500),
        Line(name="Line B", area="Packaging · B-02", status="Idle", target_output=4600),
        Line(name="Line C", area="Inspection · C-03", status="Down", target_output=3900),
    ]
    db.add_all(lines)
    db.commit()

    # 72+ hourly readings. Line C intentionally has one missing hour
    # to demonstrate honest telemetry-gap handling in the UI.
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    yesterday = date.today() - timedelta(days=1)
    patterns = [(91.8, 1.3), (76.2, 2.0), (54.6, 2.8)]

    for h in range(72, -1, -1):
        stamp = now - timedelta(hours=h)
        for idx, line in enumerate(lines):
            if idx == 2 and stamp.date() == yesterday and stamp.hour == 3:
                continue

            base_oee, scrap = patterns[idx]
            wave = ((stamp.hour * 7 + h * 3 + idx * 11) % 17) - 8
            oee = max(42, min(98, base_oee + wave * 0.65))
            target_hour = line.target_output / 12
            output = max(80, int(
                target_hour * (oee / 100) + ((h + idx * 5) % 11) * 4
            ))

            db.add(ProductionLog(
                line_id=line.id,
                recorded_at=stamp,
                output=output,
                oee=round(oee, 1),
                scrap_rate=round(max(0.5, scrap + ((h + idx) % 5) * 0.12), 2),
            ))

    base_date = date.today()

    # Normal downtime examples.
    sample = [
        (2, "Material refill", "09:42", 12),
        (3, "Sensor fault", "10:18", 15),
        (1, "Quality check", "11:35", 8),
        (2, "Operator break", "12:20", 7),
        (3, "Equipment fault", "16:10", 18),
        (1, "Material refill", "20:05", 9),
        (2, "Sensor fault", "02:15", 14),
    ]

    for line_id, reason, start, duration in sample:
        hour = int(start[:2])
        event_date = base_date if hour >= 7 else base_date
        shift = get_shift(hour)
        shift_date = shift_start_date(event_date, start)

        db.add(DowntimeLog(
            line_id=line_id,
            date=event_date,
            shift_date=shift_date,
            reason=reason,
            start_time=start,
            duration_minutes=duration,
            shift=shift,
            status="Resolved",
        ))

    # Domain examples for Part 2:
    # Line A: one continuous 48-minute stoppage.
    db.add(DowntimeLog(
        line_id=1,
        date=base_date,
        shift_date=base_date,
        reason="48-minute major stoppage",
        start_time="13:00",
        duration_minutes=48,
        shift="Morning",
        status="Resolved",
        notes="Representative major interruption for operational comparison.",
    ))

    # Line B: sixteen recurring 3-minute micro-stoppages.
    for i in range(16):
        total_minutes = 9 * 60 + i * 20
        hour, minute = divmod(total_minutes, 60)
        start = f"{hour:02d}:{minute:02d}"
        db.add(DowntimeLog(
            line_id=2,
            date=base_date,
            shift_date=base_date,
            reason="Micro-stoppage",
            start_time=start,
            duration_minutes=3,
            shift=get_shift(hour),
            status="Resolved",
            notes="Representative recurring micro-stop.",
        ))

    db.commit()
