# LinePulse — Full Stack Production Dashboard

A full-stack production operations dashboard using FastAPI + SQLite + vanilla HTML/CSS/JavaScript.

## Features
- Wall-display Overview
- Line Detail / floor-tablet view
- SQLite persistence
- 48+ hours of seeded production history for all 3 lines
- KPI/date/shift filtering
- Downtime logging with Pydantic validation
- CSV downtime export
- CORS enabled
- Live polling every 7 seconds
- Light/dark mode
- Responsive UI
- Pytest coverage for 404, 422, successful POST and shift filtering

## Run

### Windows
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

### API docs
http://127.0.0.1:8000/docs

The database is created automatically as `linepulse.db` and seeded on first startup.

## Phase 2 additions
- Calculated OEE: Availability × Performance × Quality
- Persisted live production simulation via `POST /api/live-tick`
- OEE component visibility on the Line Detail screen

## Part 2 architecture updates
- Major-stop vs micro-stop classification (<= 5 minutes)
- Downtime event count, average and longest duration
- Gap-aware hourly telemetry history
- Explicit cross-midnight Night shift windows and `shift_date`
- KPI explanations and `ANSWERS.md`

## License

LinePulse is released under the MIT License. See `LICENSE` for details.

## Contributing

Contributions, bug reports, feature requests, and pull requests are welcome.
