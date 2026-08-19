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
