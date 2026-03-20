const statusEndpoint = "/api/status";
const logEndpoint = "/api/logs";
const incidentsEndpoint = "/api/incidents";
const gapsEndpoint = "/api/gaps";
const incidentAckEndpoint = "/api/incident/ack";
const incidentSummaryEndpoint = "/api/incidents/summary";
const pollIntervalMs = 15000;

const alertsEl = document.querySelector("#alerts");
const tunnelStateEl = document.querySelector("#tunnel-state");
const devVmStateEl = document.querySelector("#dev-vm-state");
const devVmIpEl = document.querySelector("#dev-vm-ip");
const tradeVmStateEl = document.querySelector("#trade-vm-state");
const tradeVmIpEl = document.querySelector("#trade-vm-ip");
const paperStateEl = document.querySelector("#paper-state");
const paperMetaEl = document.querySelector("#paper-meta");
const recordersEl = document.querySelector("#recorders");
const boardTimestampEl = document.querySelector("#board-timestamp");
const logOutputEl = document.querySelector("#log-output");
const refreshButton = document.querySelector("#refresh-button");
const dashboardLink = document.querySelector("#dashboard-link");
const auditMdLink = document.querySelector("#audit-md-link");
const auditJsonLink = document.querySelector("#audit-json-link");
const incidentSummaryButton = document.querySelector("#incident-summary-button");
const symbolInput = document.querySelector("#symbol-input");
const chunkInput = document.querySelector("#chunk-input");
const addSymbolButton = document.querySelector("#add-symbol-button");
const tradeShellEl = document.querySelector("#command-trade-shell");
const phase3El = document.querySelector("#command-phase3");
const stackEl = document.querySelector("#command-stack");

let latestState = null;

function statusClass(level) {
  if (level === "healthy") return "status-pill status-healthy";
  if (level === "warning") return "status-pill status-warning";
  if (level === "error") return "status-pill status-error";
  return "status-pill status-neutral";
}

function formatAge(seconds) {
  if (seconds == null) return "unknown";
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ${minutes % 60}m ago`;
}

function setStatusPill(element, text, level) {
  element.className = statusClass(level);
  element.textContent = text;
}

function formatPrice(value) {
  if (value == null || Number.isNaN(Number(value))) return "n/a";
  const numeric = Number(value);
  if (Math.abs(numeric) >= 1000) return numeric.toFixed(2);
  if (Math.abs(numeric) >= 100) return numeric.toFixed(2);
  if (Math.abs(numeric) >= 1) return numeric.toFixed(4);
  return numeric.toFixed(6);
}

function formatPermil(value) {
  if (value == null || Number.isNaN(Number(value))) return "warming";
  const numeric = Number(value);
  return `${numeric > 0 ? "+" : ""}${numeric.toFixed(3)}‰`;
}

function formatPercent(value) {
  if (value == null || Number.isNaN(Number(value))) return "n/a";
  return `${Number(value).toFixed(1)}%`;
}

function priceDirectionClass(direction) {
  if (direction === "up") return "price-value price-up";
  if (direction === "down") return "price-value price-down";
  if (direction === "flat") return "price-value price-flat";
  return "price-value";
}

function renderAlerts(alerts) {
  alertsEl.innerHTML = "";
  if (!alerts.length) {
    const ok = document.createElement("div");
    ok.className = "alert alert-warning";
    ok.style.background = "var(--ok-soft)";
    ok.style.borderColor = "rgba(6, 118, 71, 0.18)";
    ok.textContent = "No active alerts. The keyless recorder path is healthy.";
    alertsEl.appendChild(ok);
    return;
  }

  for (const alert of alerts) {
    const node = document.createElement("div");
    node.className = `alert alert-${alert.level}`;
    node.textContent = alert.message;
    alertsEl.appendChild(node);
  }
}

function renderSummary(board) {
  const tunnel = board.system.tunnel;
  setStatusPill(tunnelStateEl, tunnel.active ? "Tunnel active" : "Tunnel attention", tunnel.active ? "healthy" : "warning");

  const devOk = Boolean(board.system.devVm.ip && !board.system.devVm.error);
  setStatusPill(devVmStateEl, devOk ? "VM reachable" : "VM issue", devOk ? "healthy" : "error");
  devVmIpEl.textContent = devOk ? `IP: ${board.system.devVm.ip}` : board.system.devVm.error || "No IP";

  const tradeOk = Boolean(board.system.tradeVm.ip && !board.system.tradeVm.error);
  setStatusPill(tradeVmStateEl, tradeOk ? "VM reachable" : "VM issue", tradeOk ? "healthy" : "error");
  tradeVmIpEl.textContent = tradeOk ? `IP: ${board.system.tradeVm.ip}` : board.system.tradeVm.error || "No IP";

  const paper = board.paper;
  const paperLevel = paper.process === "running" ? "healthy" : (paper.state === "idle" ? "neutral" : "warning");
  setStatusPill(paperStateEl, paper.process === "running" ? "Paper session running" : `Paper ${paper.state}`, paperLevel);
  paperMetaEl.textContent = paper.sessionId ? `Session: ${paper.sessionId}` : "No active paper session";

  boardTimestampEl.textContent = `Last refresh: ${new Date(board.system.timestamp).toLocaleString()}`;
  dashboardLink.href = board.system.dashboardUrl;
  auditMdLink.href = board.commands.auditMarkdown;
  auditJsonLink.href = board.commands.auditJson;
  tradeShellEl.textContent = board.commands.tradeShell;
  phase3El.textContent = board.commands.phase3Verify;
  stackEl.textContent = board.commands.stackFull;
}

async function doRecorderAction(action, symbol, chunkSeconds) {
  const response = await fetch(`/api/recorder/${action}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol, chunkSeconds }),
  });
  const payload = await response.json();
  latestState = payload.board;
  renderBoard(payload.board);
  if (!payload.result.ok) {
    logOutputEl.textContent = payload.result.message || "Action failed.";
  }
}

async function addWatchSymbol(symbol, chunkSeconds) {
  const response = await fetch("/api/watchlist/add", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol, chunkSeconds, startRecorder: true }),
  });
  const payload = await response.json();
  latestState = payload.board;
  renderBoard(payload.board);
  if (!payload.result.ok) {
    logOutputEl.textContent = payload.result.message || "Add symbol failed.";
    return false;
  }
  logOutputEl.textContent = `Added ${symbol} to the watchlist and started its recorder.`;
  return true;
}

async function removeWatchSymbol(symbol) {
  const response = await fetch("/api/watchlist/remove", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol }),
  });
  const payload = await response.json();
  latestState = payload.board;
  renderBoard(payload.board);
  if (!payload.result.ok) {
    logOutputEl.textContent = payload.result.message || "Remove symbol failed.";
    return;
  }
  logOutputEl.textContent = `Removed ${symbol} from the board watchlist. Recorder kept running unchanged.`;
}

async function loadLog(symbol) {
  const response = await fetch(`${logEndpoint}?symbol=${encodeURIComponent(symbol)}`);
  const payload = await response.json();
  if (!payload.ok) {
    logOutputEl.textContent = payload.error || `Failed to load ${symbol} log.`;
    return;
  }
  logOutputEl.textContent = payload.lines.length ? payload.lines.join("\n") : `No log lines for ${symbol}.`;
}

async function loadJsonLines(endpoint, symbol) {
  const response = await fetch(`${endpoint}?symbol=${encodeURIComponent(symbol)}`);
  const payload = await response.json();
  if (!payload.ok) {
    logOutputEl.textContent = payload.error || `Failed to load ${symbol} diagnostics.`;
    return;
  }
  logOutputEl.textContent = payload.rows.length
    ? JSON.stringify(payload.rows, null, 2)
    : `No rows for ${symbol}.`;
}

async function loadIncidentSummary() {
  const response = await fetch(incidentSummaryEndpoint);
  const payload = await response.json();
  if (!payload.ok) {
    logOutputEl.textContent = payload.error || "Failed to load incident summary.";
    return;
  }
  logOutputEl.textContent = payload.markdown || "No incident summary yet.";
}

async function acknowledgeIncident(incidentId) {
  const response = await fetch(incidentAckEndpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ incidentId }),
  });
  const payload = await response.json();
  latestState = payload.board;
  renderBoard(payload.board);
  logOutputEl.textContent = payload.ok
    ? `Acknowledged incident ${incidentId}.`
    : (payload.message || "Failed to acknowledge incident.");
}

function recorderCard(recorder) {
  const card = document.createElement("article");
  card.className = "recorder-card";

  const lastSession = recorder.lastSuccessSession;
  const eventCounts = lastSession?.event_counts || null;
  const live = recorder.liveObservation || null;
  const livePrice = live?.display_price ?? null;
  const bestBid = live?.best_bid ?? null;
  const bestAsk = live?.best_ask ?? null;
  const markPrice = live?.mark_price ?? null;
  const liveTime = live?.event_time ? new Date(live.event_time).toLocaleTimeString() : "waiting";
  const priceChangePermil = recorder.priceChangePermil;
  const priceDirection = recorder.priceChangeDirection || "neutral";
  const changeText = recorder.priceChangeReady
    ? `${formatPermil(priceChangePermil)} vs 1m`
    : "warming 1m window";
  const errorText = recorder.lastError
    ? recorder.recoveredFromError
      ? `Recovered from last error: ${recorder.lastError.message}`
      : `Last error: ${recorder.lastError.message}`
    : "No recent recorder error.";
  const qualityText = recorder.lastQualityClassification
    ? `${recorder.lastQualityClassification} / ${recorder.qualityState}`
    : recorder.qualityState;
  const latestIncident = recorder.latestIncident || null;
  const incidentText = latestIncident
    ? `${latestIncident.kind || "incident"}${latestIncident.acknowledged ? " (acknowledged)" : ""}`
    : "No incident logged.";
  const depthText = recorder.latestDepthUsable === false ? "depth not reusable" : "depth reusable";

  card.innerHTML = `
    <div class="recorder-top">
      <div>
        <p class="eyebrow">${recorder.symbol}</p>
        <h2>${recorder.symbol} recorder</h2>
      </div>
      <p class="${statusClass(recorder.health)}">${recorder.process === "running" ? "Running" : recorder.state}</p>
    </div>
    <p class="meta">State: ${recorder.state}</p>
    <div class="price-strip">
      <div class="price-main">
        <span class="price-label">Live captured price</span>
        <strong class="${priceDirectionClass(priceDirection)}">${formatPrice(livePrice)}</strong>
      </div>
      <div class="price-meta">
        <span class="price-change ${priceDirectionClass(priceDirection)}">${changeText}</span>
        <span>Bid ${formatPrice(bestBid)}</span>
        <span>Ask ${formatPrice(bestAsk)}</span>
        <span>Mark ${formatPrice(markPrice)}</span>
        <span>${liveTime}</span>
      </div>
    </div>
    <div class="stats">
      <div class="stat">
        <span class="stat-label">Chunk size</span>
        <strong>${recorder.chunkSeconds ?? "n/a"}s</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Captures completed</span>
        <strong>${recorder.capturesCompleted ?? "n/a"}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Last state update</span>
        <strong>${formatAge(recorder.secondsSinceUpdate)}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Current capture</span>
        <strong>${recorder.currentCaptureId ?? "idle"}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Quality</span>
        <strong>${qualityText}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Depth status</span>
        <strong>${depthText}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Discontinuity today</span>
        <strong>${recorder.discontinuitySeconds ?? 0}s</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Chunk success rate</span>
        <strong>${formatPercent(recorder.chunkSuccessRatePercent)}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Last good chunk</span>
        <strong>${formatAge(recorder.ageOfLastGoodChunkSeconds)}</strong>
      </div>
      <div class="stat">
        <span class="stat-label">Recorder restarts</span>
        <strong>${recorder.restartCount ?? 0}</strong>
      </div>
    </div>
    <p class="meta">${errorText}</p>
    <p class="meta">Latest incident: ${incidentText}</p>
    <p class="meta">${eventCounts ? `Last success counts: depth ${eventCounts.depth}, trades ${eventCounts.aggTrade}` : "No completed chunk yet in this runtime state."}</p>
    <div class="actions">
      <input type="number" min="30" step="30" value="${recorder.chunkSeconds ?? 300}" data-chunk-for="${recorder.symbol}" />
      <button type="button" data-action="start" data-symbol="${recorder.symbol}">Start</button>
      <button type="button" class="secondary" data-action="restart" data-symbol="${recorder.symbol}">Restart</button>
      <button type="button" class="secondary" data-action="stop" data-symbol="${recorder.symbol}">Stop</button>
      <button type="button" class="secondary" data-log-symbol="${recorder.symbol}">Log</button>
      <button type="button" class="secondary" data-incidents-symbol="${recorder.symbol}">Incidents</button>
      <button type="button" class="secondary" data-gaps-symbol="${recorder.symbol}">Gaps</button>
      ${latestIncident && latestIncident.incident_id && !latestIncident.acknowledged ? `<button type="button" class="secondary" data-ack-incident="${latestIncident.incident_id}">Acknowledge</button>` : ""}
      <button type="button" class="secondary" data-unwatch-symbol="${recorder.symbol}">Unwatch</button>
    </div>
  `;
  return card;
}

function renderRecorders(recorders) {
  recordersEl.innerHTML = "";
  for (const recorder of recorders) {
    recordersEl.appendChild(recorderCard(recorder));
  }

  recordersEl.querySelectorAll("[data-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      const symbol = button.getAttribute("data-symbol");
      const action = button.getAttribute("data-action");
      const chunkInput = recordersEl.querySelector(`[data-chunk-for="${symbol}"]`);
      const chunkSeconds = Number(chunkInput?.value || 300);
      await doRecorderAction(action, symbol, chunkSeconds);
    });
  });

  recordersEl.querySelectorAll("[data-log-symbol]").forEach((button) => {
    button.addEventListener("click", async () => {
      const symbol = button.getAttribute("data-log-symbol");
      await loadLog(symbol);
    });
  });

  recordersEl.querySelectorAll("[data-unwatch-symbol]").forEach((button) => {
    button.addEventListener("click", async () => {
      const symbol = button.getAttribute("data-unwatch-symbol");
      await removeWatchSymbol(symbol);
    });
  });

  recordersEl.querySelectorAll("[data-incidents-symbol]").forEach((button) => {
    button.addEventListener("click", async () => {
      const symbol = button.getAttribute("data-incidents-symbol");
      await loadJsonLines(incidentsEndpoint, symbol);
    });
  });

  recordersEl.querySelectorAll("[data-gaps-symbol]").forEach((button) => {
    button.addEventListener("click", async () => {
      const symbol = button.getAttribute("data-gaps-symbol");
      await loadJsonLines(gapsEndpoint, symbol);
    });
  });

  recordersEl.querySelectorAll("[data-ack-incident]").forEach((button) => {
    button.addEventListener("click", async () => {
      const incidentId = button.getAttribute("data-ack-incident");
      await acknowledgeIncident(incidentId);
    });
  });
}

function renderBoard(board) {
  renderAlerts(board.alerts || []);
  renderSummary(board);
  renderRecorders(board.recorders || []);
}

async function refreshBoard() {
  const response = await fetch(statusEndpoint);
  const board = await response.json();
  latestState = board;
  renderBoard(board);
}

refreshButton.addEventListener("click", async () => {
  await refreshBoard();
});

addSymbolButton.addEventListener("click", async () => {
  const symbol = symbolInput.value.trim().toUpperCase();
  const chunkSeconds = Number(chunkInput.value || 300);
  if (!symbol) {
    logOutputEl.textContent = "Enter a symbol first, for example SOLUSDT.";
    return;
  }
  const ok = await addWatchSymbol(symbol, chunkSeconds);
  if (ok) {
    symbolInput.value = "";
  }
});

incidentSummaryButton.addEventListener("click", async () => {
  await loadIncidentSummary();
});

refreshBoard();
setInterval(refreshBoard, pollIntervalMs);
