# Part 2 — Domain & Architectural Intuition

## 1. KPI Definitions
- **OEE:** A single score showing how effectively a production line is operating using availability, performance and quality.
- **Availability:** How much planned production time the line was available.
- **Performance:** How close the line's production rate was to its expected rate.
- **Quality:** The share of output that meets quality requirements.
- **Output:** The number of units produced.
- **Downtime:** Time when the line was unavailable.
- **Downtime events:** Number of separate interruptions.
- **Micro-stops:** Short interruptions of 5 minutes or less; repeated micro-stops can indicate process instability.

## 2. Chart Selection
A line chart is used for production history because output is time-series data. It makes trends, drops and spikes easy to identify. A bar chart is better for category comparison and a pie chart is not appropriate for continuous production movement.

## 3. Screen Split Rationale
The Overview is optimized for a wall display: large, scannable status signals and headline KPIs. The Detail screen is optimized for a floor tablet: filters, trends, downtime logging and CSV export. Combining everything would create information overload and reduce the speed of detecting production issues.

## 4. OEE vs Micro-Downtimes
Two lines can have the same OEE but very different problems. One 48-minute stoppage suggests a major failure or planned interruption. Sixteen 3-minute stoppages suggest recurring instability such as jams, sensors or material flow. The UI therefore shows total downtime, event count, longest event and micro-stop count, and labels each event as a major stop or micro-stop.

## 5. Handling Telemetry Gaps
A missing hour is shown as a visible chart gap rather than silently skipped or interpolated. Interpolation would invent data, while skipping could make the trend look continuous. The API marks missing readings with `gap: true` and the UI shows a telemetry-gap warning.

## 6. Night Shift Boundary Handling
The selected date is the shift start date. Morning is 07:00–15:00, Afternoon is 15:00–23:00, and Night is 23:00–07:00 across midnight. For example, Night on 2026-08-08 means 2026-08-08 23:00 through 2026-08-09 07:00. The backend uses an explicit shift window and stores `shift_date`, preventing after-midnight Night data from leaking into the next day's Morning shift.
