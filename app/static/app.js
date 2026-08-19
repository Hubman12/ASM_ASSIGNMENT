const API_BASE = "http://127.0.0.1:8000";

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

let lines = [];

const today = new Date().toISOString().slice(0, 10);

function getApiUrl(url) {
  if (url.startsWith("http")) {
    return url;
  }

  return `${API_BASE}${url}`;
}

async function api(url, options = {}) {
  const response = await fetch(getApiUrl(url), options);

  if (!response.ok) {
    let error = {};

    try {
      error = await response.json();
    } catch (_) {}

    throw new Error(error.detail || `Request failed (${response.status})`);
  }

  return response;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => {
    const map = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;",
    };

    return map[char];
  });
}

function showToast(message, isError = false) {
  const toast = $("#toast");

  if (!toast) {
    return;
  }

  toast.textContent = message;
  toast.style.background = isError ? "#8e3037" : "#15202b";
  toast.classList.remove("hidden");

  clearTimeout(window.toastTimer);

  window.toastTimer = setTimeout(() => {
    toast.classList.add("hidden");
  }, 3000);
}

function getCurrentTime() {
  return new Date().toTimeString().slice(0, 5);
}

function updateClock() {
  const clock = $("#clock");

  if (!clock) {
    return;
  }

  const now = new Date();

  clock.textContent = now.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

updateClock();
setInterval(updateClock, 1000);

function initializeTheme() {
  const savedTheme = localStorage.getItem("theme");

  if (savedTheme === "dark") {
    document.body.classList.add("dark");

    if ($("#theme")) {
      $("#theme").textContent = "☀";
    }
  }
}

function toggleTheme() {
  document.body.classList.toggle("dark");

  const dark = document.body.classList.contains("dark");

  localStorage.setItem("theme", dark ? "dark" : "light");

  if ($("#theme")) {
    $("#theme").textContent = dark ? "☀" : "☾";
  }
}

initializeTheme();

if ($("#theme")) {
  $("#theme").addEventListener("click", toggleTheme);
}

async function loadLines() {
  try {
    const response = await api("/api/lines");

    lines = await response.json();

    populateLineSelectors();

    renderLines(lines);

    await refreshOverview();
  } catch (error) {
    console.error("loadLines:", error);
    showToast(error.message, true);
  }
}

// --------------------------------------------------
// SELECT DROPDOWNS
// --------------------------------------------------

function populateLineSelectors() {
  const lineFilter = $("#line");
  const formLine = $("#formLine");

  if (lineFilter) {
    lineFilter.innerHTML =
      `<option value="">All lines</option>` +
      lines
        .map(
          (line) =>
            `<option value="${line.id}">${escapeHtml(line.name)}</option>`,
        )
        .join("");
  }

  if (formLine) {
    formLine.innerHTML = lines
      .map(
        (line) =>
          `<option value="${line.id}">${escapeHtml(line.name)}</option>`,
      )
      .join("");
  }
}

function renderLines(data) {
  const container = $("#lines");

  if (!container) {
    return;
  }

  if (!data || data.length === 0) {
    container.innerHTML = `
            <div class="empty">
                No production line data available.
            </div>
        `;

    return;
  }

  container.innerHTML = data
    .map((line) => {
      const statusClass = String(line.status || "Down").toLowerCase();

      const microStops = Number(line.micro_stops || 0);

      const eventCount = Number(line.downtime_events || 0);

      return `
                <article class="line">

                    <div class="linehead">

                        <div class="linename">

                            <i class="dot ${statusClass}"></i>

                            <div>
                                <h3>${escapeHtml(line.name)}</h3>
                                <p>${escapeHtml(line.area)}</p>
                            </div>

                        </div>

                        <span class="pill ${statusClass}">
                            ${escapeHtml(String(line.status).toUpperCase())}
                        </span>

                    </div>


                    <div class="metrics">

                        <div>
                            <small>OEE</small>
                            <b>${Number(line.oee || 0).toFixed(1)}%</b>
                        </div>

                        <div>
                            <small>Output</small>
                            <b>${Math.round(
                              Number(line.output || 0),
                            ).toLocaleString()}</b>
                        </div>

                        <div>
                            <small>Downtime</small>
                            <b>${Number(line.downtime_minutes || 0)} min</b>
                        </div>

                    </div>


                    <div class="linefoot">

                        Current issue:
                        <b>
                            ${escapeHtml(line.headline || "No active issues")}
                        </b>

                    </div>


                    <div class="event-summary">

                        <span>
                            ${eventCount} event${eventCount === 1 ? "" : "s"}
                        </span>

                        ${
                          microStops > 0
                            ? `
                            <span class="micro-badge">
                                ⚠ ${microStops} micro-stops
                            </span>
                        `
                            : ""
                        }

                    </div>

                </article>
            `;
    })
    .join("");
}

async function refreshOverview() {
  try {
    // Generate a new simulated production reading.
    try {
      await api("/api/live-tick", {
        method: "POST",
      });
    } catch (error) {
      console.warn("Live tick failed:", error.message);
    }

    if (!lines.length) {
      return;
    }

    const results = await Promise.all(
      lines.map(async (line) => {
        const response = await api(`/api/lines/${line.id}/kpis?date=${today}`);

        return response.json();
      }),
    );

    const averageOee =
      results.length > 0
        ? results.reduce((sum, item) => sum + Number(item.oee || 0), 0) /
          results.length
        : 0;

    const totalOutput = results.reduce(
      (sum, item) => sum + Number(item.output || 0),
      0,
    );

    const totalDowntime = results.reduce(
      (sum, item) => sum + Number(item.downtime_minutes || 0),
      0,
    );

    // OEE
    if ($("#oee")) {
      $("#oee").innerHTML = `${averageOee.toFixed(1)}<em>%</em>`;
    }

    if ($("#oeeBar")) {
      $("#oeeBar").style.width = `${Math.min(100, averageOee)}%`;
    }

    // Output
    if ($("#output")) {
      $("#output").innerHTML =
        `${Math.round(totalOutput).toLocaleString()}<em> pcs</em>`;
    }

    if ($("#outputPct")) {
      const percentage = Math.min(100, Math.round((totalOutput / 13000) * 100));

      $("#outputPct").textContent = `${percentage}% complete`;
    }

    // Downtime
    if ($("#downtime")) {
      $("#downtime").innerHTML = `${totalDowntime}<em> min</em>`;
    }

    // Update line cards
    const updatedLines = lines.map((line, index) => ({
      ...line,
      oee: results[index]?.oee || 0,
      output: results[index]?.output || 0,
      downtime_minutes: results[index]?.downtime_minutes || 0,
      downtime_events: results[index]?.downtime_events || 0,
      micro_stops: results[index]?.micro_stops || 0,
    }));

    renderLines(updatedLines);
  } catch (error) {
    console.error("refreshOverview:", error);
  }
}

function showView(view) {
  const overview = $("#overview");
  const detail = $("#detail");
  const title = $("#title");

  if (!overview || !detail) {
    return;
  }

  if (view === "overview") {
    overview.classList.remove("hidden");
    detail.classList.add("hidden");

    if (title) {
      title.textContent = "Production overview";
    }
  } else {
    overview.classList.add("hidden");
    detail.classList.remove("hidden");

    if (title) {
      title.textContent = "Line detail & downtime";
    }

    loadDetail();
  }

  $$(".nav").forEach((item) => {
    item.classList.toggle("active", item.dataset.view === view);
  });
}

// Navigation
$$(".nav").forEach((button) => {
  button.addEventListener("click", () => {
    showView(button.dataset.view);
  });
});

if ($("#details")) {
  $("#details").addEventListener("click", () => {
    showView("detail");
  });
}

if ($("#back")) {
  $("#back").addEventListener("click", () => {
    showView("overview");
  });
}

if ($("#inspect")) {
  $("#inspect").addEventListener("click", async () => {
    showView("detail");

    const lineB = lines.find((line) => line.name === "Line B");

    if (lineB && $("#line")) {
      $("#line").value = String(lineB.id);

      await loadDetail();
    }
  });
}

async function loadDetail() {
  try {
    if (!lines.length) {
      return;
    }

    const selectedLine = $("#line")?.value || String(lines[0].id);

    const selectedDate = $("#date")?.value || today;

    const selectedShift = $("#shift")?.value || "";

    const query = new URLSearchParams();

    if (selectedDate) {
      query.set("date", selectedDate);
    }

    if (selectedShift) {
      query.set("shift", selectedShift);
    }

    // KPI
    const kpiResponse = await api(
      `/api/lines/${selectedLine}/kpis?${query.toString()}`,
    );

    const kpi = await kpiResponse.json();

    updateDetailKpis(kpi, selectedDate, selectedShift);

    // Production history
    const historyResponse = await api(
      `/api/lines/${selectedLine}/production-history?date=${selectedDate}`,
    );

    const history = await historyResponse.json();

    drawChart(history);

    // Downtime
    const downtimeResponse = await api(
      `/api/lines/${selectedLine}/downtime-log?${query.toString()}`,
    );

    const downtime = await downtimeResponse.json();

    renderDowntimeTable(downtime);

    // Line snapshots
    await renderSnapshots(selectedDate, selectedShift);
  } catch (error) {
    console.error("loadDetail:", error);
    showToast(error.message, true);
  }
}

function updateDetailKpis(kpi, selectedDate, selectedShift) {
  if ($("#period")) {
    const dateText = selectedDate || "All dates";
    const shiftText = selectedShift || "All shifts";

    $("#period").textContent = `${dateText} · ${shiftText}`;
  }

  if ($("#availability")) {
    $("#availability").textContent =
      `${Number(kpi.availability || 0).toFixed(1)}%`;
  }

  if ($("#performance")) {
    $("#performance").textContent =
      `${Number(kpi.performance || 0).toFixed(1)}%`;
  }

  if ($("#scrap")) {
    $("#scrap").textContent = `${Number(kpi.quality || 0).toFixed(1)}%`;
  }

  if ($("#detailDown")) {
    $("#detailDown").textContent = `${Number(kpi.downtime_minutes || 0)} min`;
  }

  if ($("#eventCount")) {
    $("#eventCount").textContent = Number(kpi.downtime_events || 0);
  }

  if ($("#microStops")) {
    $("#microStops").textContent = Number(kpi.micro_stops || 0);
  }
}

async function renderSnapshots(date, shift) {
  const snapshot = $("#snapshot");

  if (!snapshot) {
    return;
  }

  const query = new URLSearchParams();

  if (date) {
    query.set("date", date);
  }

  if (shift) {
    query.set("shift", shift);
  }

  const results = await Promise.all(
    lines.map(async (line) => {
      const response = await api(
        `/api/lines/${line.id}/kpis?${query.toString()}`,
      );

      return response.json();
    }),
  );

  snapshot.innerHTML = results
    .map((item, index) => {
      const line = lines[index];

      const statusClass = String(line.status || "Down").toLowerCase();

      const oee = Number(item.oee || 0);

      return `
                <div class="snap">

                    <i class="dot ${statusClass}"></i>

                    <b>
                        ${escapeHtml(line.name)}
                    </b>

                    <div class="mini">
                        <i style="width:${Math.min(100, oee)}%"></i>
                    </div>

                    <strong>
                        ${oee.toFixed(1)}%
                    </strong>

                </div>
            `;
    })
    .join("");
}

function drawChart(history) {
  const svg = $("#chartSegments");
  const notice = $("#gapNotice");

  if (!svg) {
    return;
  }

  svg.innerHTML = "";

  if (!history || history.length === 0) {
    if (notice) {
      notice.textContent = "⚠ No data available for this period.";

      notice.classList.remove("hidden");
    }

    return;
  }

  const gapCount = history.filter((item) => item.gap === true).length;

  if (notice) {
    if (gapCount > 0) {
      notice.textContent = `⚠ Telemetry Gap: ${gapCount} missing reading${
        gapCount === 1 ? "" : "s"
      }. No data is available for this period.`;

      notice.classList.remove("hidden");
    } else {
      notice.classList.add("hidden");
    }
  }

  const validValues = history
    .filter(
      (item) => !item.gap && item.output !== null && item.output !== undefined,
    )
    .map((item) => Number(item.output));

  if (validValues.length < 2) {
    return;
  }

  const min = Math.min(...validValues);
  const max = Math.max(...validValues);

  const step = 760 / Math.max(1, history.length - 1);

  let segment = [];

  function flushSegment() {
    if (segment.length < 2) {
      segment = [];
      return;
    }

    const points = segment
      .map((item) => {
        const y = 220 - ((item.output - min) / Math.max(1, max - min)) * 165;

        const x = Math.round(item.index * step);

        return `${x},${Math.round(y)}`;
      })
      .join(" ");

    const polyline = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "polyline",
    );

    polyline.setAttribute("points", points);

    polyline.setAttribute("class", "trend-segment");

    svg.appendChild(polyline);

    segment = [];
  }

  history.forEach((item, index) => {
    if (item.gap || item.output === null || item.output === undefined) {
      flushSegment();
      return;
    }

    segment.push({
      index,
      output: Number(item.output),
    });
  });

  flushSegment();
}

function renderDowntimeTable(rows) {
  const table = $("#table");
  const empty = $("#empty");

  if (!table) {
    return;
  }

  if (!rows || rows.length === 0) {
    table.innerHTML = "";

    if (empty) {
      empty.classList.remove("hidden");
    }

    return;
  }

  if (empty) {
    empty.classList.add("hidden");
  }

  table.innerHTML = rows
    .map((row) => {
      const line = lines.find((item) => item.id === row.line_id);

      const isMicro = Number(row.duration_minutes) <= 5;

      return `
                <tr>

                    <td>
                        <b>
                            ${escapeHtml(line?.name || "Line")}
                        </b>
                    </td>

                    <td>
                        ${escapeHtml(row.reason)}
                    </td>

                    <td>
                        ${escapeHtml(row.start_time)}
                    </td>

                    <td>
                        <b>
                            ${Number(row.duration_minutes)} min
                        </b>
                    </td>

                    <td>
                        ${escapeHtml(row.shift)}
                    </td>

                    <td>
                        <span class="${
                          isMicro ? "micro-badge" : "major-badge"
                        }">
                            ${isMicro ? "Micro-stop" : "Major stop"}
                        </span>
                    </td>

                    <td>
                        <span class="status">
                            ${escapeHtml(row.status)}
                        </span>
                    </td>

                </tr>
            `;
    })
    .join("");
}

if ($("#date")) {
  $("#date").value = today;
}

if ($("#date")) {
  $("#date").addEventListener("change", loadDetail);
}

if ($("#shift")) {
  $("#shift").addEventListener("change", loadDetail);
}

if ($("#line")) {
  $("#line").addEventListener("change", loadDetail);
}

// --------------------------------------------------
// DOWNTIME MODAL
// --------------------------------------------------

function openModal() {
  if (!$("#modal")) {
    return;
  }

  $("#modal").classList.remove("hidden");

  if ($("#eventDate")) {
    $("#eventDate").value = $("#date")?.value || today;
  }

  if ($("#start")) {
    $("#start").value = getCurrentTime();
  }
}

function closeModal() {
  if (!$("#modal")) {
    return;
  }

  $("#modal").classList.add("hidden");

  if ($("#form")) {
    $("#form").reset();
  }
}

if ($("#add")) {
  $("#add").addEventListener("click", openModal);
}

if ($("#close")) {
  $("#close").addEventListener("click", closeModal);
}

if ($("#cancel")) {
  $("#cancel").addEventListener("click", closeModal);
}

if ($("#modal")) {
  $("#modal").addEventListener("click", (event) => {
    if (event.target === $("#modal")) {
      closeModal();
    }
  });
}

if ($("#form")) {
  $("#form").addEventListener("submit", async (event) => {
    event.preventDefault();

    try {
      const lineId = $("#formLine")?.value;

      const eventDate = $("#eventDate")?.value || today;

      const reason = $("#reason")?.value?.trim() || "";

      const startTime = $("#start")?.value || "";

      const duration = Number($("#duration")?.value || 0);

      const notes = $("#notes")?.value?.trim() || null;

      if (!lineId) {
        throw new Error("Please select a line.");
      }

      if (!reason) {
        throw new Error("Please enter a downtime reason.");
      }

      if (!startTime) {
        throw new Error("Please enter a start time.");
      }

      if (duration <= 0) {
        throw new Error("Duration must be greater than zero.");
      }

      await api(`/api/lines/${lineId}/downtime-log`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          event_date: eventDate,
          reason,
          start_time: startTime,
          duration_minutes: duration,
          notes,
        }),
      });

      closeModal();

      showToast("Downtime saved successfully.");

      await loadLines();

      if (!$("#detail")?.classList.contains("hidden")) {
        await loadDetail();
      }
    } catch (error) {
      console.error("Downtime save error:", error);

      showToast(error.message, true);
    }
  });
}

if ($("#export")) {
  $("#export").addEventListener("click", () => {
    const selectedLine = $("#line")?.value || lines[0]?.id;

    if (!selectedLine) {
      showToast("Please select a line.", true);

      return;
    }

    const query = new URLSearchParams();

    const selectedDate = $("#date")?.value;

    const selectedShift = $("#shift")?.value;

    if (selectedDate) {
      query.set("date", selectedDate);
    }

    if (selectedShift) {
      query.set("shift", selectedShift);
    }

    const url = `${API_BASE}/api/lines/${selectedLine}/downtime-log/export?${query.toString()}`;

    window.location.href = url;
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadLines();
});

setInterval(async () => {
  try {
    const overview = $("#overview");
    const detail = $("#detail");

    if (overview && !overview.classList.contains("hidden")) {
      await refreshOverview();
    }

    if (detail && !detail.classList.contains("hidden")) {
      await loadDetail();
    }
  } catch (error) {
    console.error("Live update error:", error);
  }
}, 10000);
