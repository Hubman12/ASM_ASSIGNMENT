# Part 2 — Domain & Architectural Intuition

Please answer each of the 6 questions below in 3–5 sentences.

### Q1: KPI Definitions
*What does each KPI you picked actually mean, in plain language?*
> **Answer**:
OEE: A single score showing how effectively a production line is operating using availability, performance and quality.
vailability:How much planned production time the line was available.
Performance:How close the line's production rate was to its expected rate.
Quality:The share of output that meets quality requirements.
Output:The number of units produced.
Downtime:Time when the line was unavailable.
Downtime events:Number of separate interruptions.
Micro-stops:Short interruptions of 5 minutes or less; repeated micro-stops can indicate process instability

---

### Q2: Chart Selection
*Why this chart type for this KPI, over the alternatives?*
> **Answer**:
A line chart is used for production history because output is time-series data. It makes trends, drops and spikes easy to identify. A bar chart is better for category comparison and a pie chart is not appropriate for continuous production movement.

---

### Q3: Screen Split Rationale
*What belongs on the Overview screen vs. the Detail screen, and why? What would happen if you put everything on one screen?*
> **Answer**:
I divided the screens into Overview and Detail according to the context in which they are used. The Overview is intended for visualizing on a wall, so it displays only the most important status indicators and key performance ratios in a form easy to scan. The second screen is used for the manager, so it makes sense to add several types of operators’ tools. All of them together would only complicate the interface and decrease the information’s scanability in any case.

---

### Q4: OEE vs. Micro-Downtimes (Edge Case)
*Two lines show identical 80% OEE, but Line A has 1 continuous 48-minute downtime event while Line B has 16 separate 3-minute micro-stoppages. What might that difference actually mean on the floor, and how would you flag it visually so a manager notices without reading the numbers?*
> **Answer**: 
Two lines can have the same OEE but have an entirely different set of issues causing their performance. For example, one line might be down 48 minutes because of a large stoppage or planned maintenance, and another line could be down 48 minutes because of sixteen, 3 minute stoppages. The UI would distinguish between a large stoppage and micro-stoppages. The UI displays total downtime, the number of stoppages, the longest stoppage, and the count of micro-stoppages and labels them as either major stoppages or micro-stoppages.
---

### Q5: Telemetry Gaps
*Real sensor data has gaps and faults. If an hour of data is missing for a line, what should the chart do — skip it silently, show a gap, or show an error state? Pick one and say why.*
> **Answer**: 
If sensor data is unavailable for an hour, a message indicating that there is no data appears instead of the estimated value. It is visible on the production chart as a gap at the point of missing data accompanied by a Telemetry Gap warning. It clearly indicates that no data was available for the given hour, preventing the user from mistakenly assuming that there was a value due to the chart’s continuity.
---

### Q6: Night Shift Boundary Handling
*Shift 3 (Night) runs from 23:00 to 07:00 across calendar midnight. How is your data model/query structured to ensure querying for date `YYYY-MM-DD` and shift `Night` captures data up to 07:00 the next day without leaking into Morning shift?*
> **Answer**: 
In the case of the Night shift, I consider the choose date to be the starting date of the shift.Choosing Night for 2026-08-09 will equate to 2026-08-09 23:00 to 2026-08-10 07:00. In backend, a specific start and end datetime is used for the shift instead of just relying on the calendar date to ensure that any Night shift occurring post-midnight does not fall under the next morning's Morning shift."
