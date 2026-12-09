"use strict";

const $ = id => document.getElementById(id);
const paths = {
  polygon: '<path d="m5 5 14 2-3 12-12-3Z"/><g fill="currentColor"><rect x="3" y="3" width="4" height="4" rx=".7"/><rect x="17" y="5" width="4" height="4" rx=".7"/><rect x="14" y="17" width="4" height="4" rx=".7"/><rect x="2" y="14" width="4" height="4" rx=".7"/></g>',
  video: '<rect x="2.5" y="5.5" width="13.5" height="13" rx="2.5"/><path d="m16 10 5-3v10l-5-3z"/>',
  file: '<path d="M6 3h8l4 4v14H6z M14 3v5h4"/>',
  chart: '<path d="M3 20h18 M6 16v-5m6 5V4m6 12V8"/>',
  table: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18m-12 0v10m6-10v10"/>',
  activity: '<path d="M2 12h5l3-7 4 14 3-7h5"/>',
  repeat: '<path d="M20 9a5 5 0 0 0-5-5H9M9 2 6 4l3 3m-5 8a5 5 0 0 0 5 5h6m0 2 3-2-3-3"/>',
  expand: '<path d="M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5"/>',
  contract: '<path d="M9 4v5H4m11-5v5h5M4 15h5v5m6 0v-5h5"/>',
  layers: '<path d="m3 8 9-5 9 5-9 5z M3 12l9 5 9-5m-18 4 9 5 9-5"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  undo: '<path d="M8 5 3 10l5 4 M3 10h11c5 0 7 3 7 8"/>',
  trash: '<path d="M3 6h18M9 6V3h6v3m-10 0 1 14h12l1-14m-9 4v6m4-6v6"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  pause: '<g fill="currentColor" stroke="none"><rect x="6" y="4" width="4" height="16" rx=".7"/><rect x="14" y="4" width="4" height="16" rx=".7"/></g>',
  play: '<path fill="currentColor" d="m7 4 12 8-12 8z"/>',
  lane: '<path d="m4 20 3-16m13 16L17 4M12 5v3m0 4v3m0 3v2"/>',
  car: '<path d="m5 10 2-5h10l2 5m-15 0h16l1 3v5H3v-5z m1 8v2m14-2v2M6 14h2m8 0h2"/>',
  truck: '<path d="M2 6h12v11H2z M14 10h4l4 4v3h-8"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>',
  bus: '<rect x="5" y="3" width="14" height="17" rx="3"/><path d="M5 7h14m-14 6h14m-12 7v1m10-1v1m-9-5h1m6 0h1"/>',
  bike: '<circle cx="5" cy="16" r="4"/><circle cx="19" cy="16" r="4"/><path d="m5 16 4-8 5 8H5m7-12h4l3 12M7 8h4"/>',
  walk: '<circle cx="14" cy="4" r="2"/><path d="m6 13 3-5 4-1 2 5 4 2m-7-6-2 7-5 6m5-7 4 3 1 5"/>',
  wheelchair: '<circle cx="12" cy="4" r="2"/><path d="m11 8 1 5h5l3 6m-9-9 5 1M9 10a6 6 0 1 0 6 9"/>',
  paw: '<path d="M7 17c0-3 3-6 5-6s5 3 5 6c0 3-3 3-5 2-2 1-5 1-5-2z"/><ellipse cx="5" cy="9" rx="1.5" ry="2"/><ellipse cx="10" cy="6" rx="1.5" ry="2"/><ellipse cx="15" cy="6" rx="1.5" ry="2"/><ellipse cx="20" cy="10" rx="1.5" ry="2"/>',
  scooter: '<circle cx="5" cy="18" r="2.5"/><circle cx="19" cy="18" r="2.5"/><path d="M5 18h8l4-6m2 6-3-14h-4"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>'
};
const ico = name => '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">' + paths[name] + '</svg>';
document.querySelectorAll("[data-icon]").forEach(node => { node.outerHTML = ico(node.dataset.icon); });
const clamp = (n, low, high) => Math.min(high, Math.max(low, n));
const fmt = new Intl.NumberFormat("ru");
const lanes = ["1", "2"];
const colors = { "1": "#29debb", "2": "#83a5ff" };
const laneName = id => "Полоса " + id;
const escapeText = text => String(text ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clockTime = value => {
  if (!Number.isFinite(value)) return "--:--";
  const s = Math.max(0, Math.floor(value));
  const pad = n => String(n).padStart(2, "0");
  return (s >= 3600 ? Math.floor(s / 3600) + ":" : "") + pad(Math.floor(s / 60) % 60) + ":" + pad(s % 60);
};
function objectIcon(info) {
  const name = (info.id + " " + info.name).toLowerCase();
  if (/bus|автобус/.test(name)) return "bus";
  if (/truck|груз|камаз/.test(name)) return "truck";
  if (/bike|cycle|вело|мото/.test(name)) return "bike";
  if (/pedestrian|пешех|человек/.test(name)) return "walk";
  if (/animal|животное/.test(name)) return "paw";
  if (/wheelchair|коляска/.test(name)) return "wheelchair";
  if (/scooter|самокат/.test(name)) return "scooter";
  return "car";
}
let state = null;
let draft = null;
let selected = "1";
let draftRevision = 0;
let history = {};
let dragged = null;
let keyboardCursor = null;
let busy = false;
let online = false;
let requestVersion = 0;
let streamRetry = null;
let streamBroken = false;
let resizeFrame = null;
let pageMessage = "";
let editorMessage = "";

function setMarkup(node, html) {
  if (node.dataset.lastMarkup !== html) {
    node.innerHTML = html;
    node.dataset.lastMarkup = html;
  }
}
function setIconButton(button, icon, name) {
  setMarkup(button, ico(icon));
  button.title = name;
  button.setAttribute("aria-label", name);
}
function layoutVideo() {
  const stage = $("stage");
  const frameWidth = state?.width || $("stream").naturalWidth;
  const frameHeight = state?.height || $("stream").naturalHeight;
  if (!frameWidth || !frameHeight || !stage.clientWidth || !stage.clientHeight) return;
  const scale = Math.min(stage.clientWidth / frameWidth, stage.clientHeight / frameHeight);
  $("plane").style.width = frameWidth * scale + "px";
  $("plane").style.height = frameHeight * scale + "px";
  draw();
}
function updateStream() {
  const ready = !streamBroken && $("stream").naturalWidth > 0;
  $("stage").classList.toggle("streaming", ready);
  $("stream-status").hidden = ready;
  $("stream-status").querySelector("span").textContent = streamBroken ? "Переподключение к видеопотоку" : "Ожидание видеопотока";
}
$("stream").addEventListener("load", () => { streamBroken = false; updateStream(); layoutVideo(); });
$("stream").addEventListener("error", () => {
  streamBroken = true;
  updateStream();
  clearTimeout(streamRetry);
  streamRetry = setTimeout(() => { $("stream").src = "/stream.mjpg?retry=" + Date.now(); }, 2300);
});
new ResizeObserver(() => {
  cancelAnimationFrame(resizeFrame);
  resizeFrame = requestAnimationFrame(layoutVideo);
}).observe($("stage"));

function draw() {
  const svg = $("zones"), w = svg.clientWidth, h = svg.clientHeight;
  if (!w || !h) return;
  svg.setAttribute("viewBox", "0 0 " + w + " " + h);
  const zones = draft || state?.zones || [];
  let html = "";
  for (const zone of zones) {
    const points = zone.points.map(([x, y]) => [x * w, y * h]);
    if (!points.length) continue;
    const id = String(zone.id), color = colors[id];
    if (!color) continue;
    const active = draft && id === selected;
    const coords = points.map(p => p.join(",")).join(" ");
    const kind = points.length > 2 ? "polygon" : "polyline";
    html += '<' + kind + ' points="' + coords + '" fill="' + color + '" fill-opacity=".12" stroke="' + color + '" stroke-width="' + (active ? 3 : 2) + '" stroke-linejoin="round"/>';
    if (points.length > 2) {
      const ys = points.map(p => p[1]);
      const top = Math.min(...ys);
      const gateY = top + .55 * (Math.max(...ys) - top);
      html += '<defs><clipPath id="gate-' + id + '"><polygon points="' + coords + '"/></clipPath></defs><path d="M0 ' + gateY + 'H' + w + '" clip-path="url(#gate-' + id + ')" stroke="' + color + '" stroke-width="2" stroke-dasharray="7 5" pointer-events="none"/>';
    }
    if (active) {
      points.forEach(([x, y], i) => {
        html += '<circle cx="' + x + '" cy="' + y + '" r="5" fill="#163638" stroke="' + color + '" stroke-width="2"/><circle data-point="' + i + '" cx="' + x + '" cy="' + y + '" r="12" fill="transparent" style="cursor:grab"/>';
      });
    } else {
      const top = points.reduce((a, b) => a[1] < b[1] ? a : b);
      const labelWidth = w < 520 ? 28 : 65, label = w < 520 ? "П" + id : laneName(id);
      const tx = clamp(top[0], 3, Math.max(3, w - labelWidth - 3)), ty = clamp(top[1] - 25, 3, Math.max(3, h - 24));
      html += '<g pointer-events="none"><rect x="' + tx + '" y="' + ty + '" width="' + labelWidth + '" height="21" rx="4" fill="' + color + '"/><text x="' + (tx + 7) + '" y="' + (ty + 15) + '" fill="#132f35" font-family="Segoe UI, sans-serif" font-size="12" font-weight="650">' + label + '</text></g>';
    }
  }
  if (keyboardCursor && draft) {
    const [x,y] = [keyboardCursor[0] * w, keyboardCursor[1] * h];
    html += '<path d="M' + (x-7) + ' ' + y + 'h14 M' + x + ' ' + (y-7) + 'v14" stroke="white" stroke-width="2"/>';
  }
  svg.innerHTML = html;
}

function showStats() {
  const classes = state?.classes || [];
  const count = (id, name) => Number(state?.stats?.[id]?.[name] || 0);
  const totals = lanes.map(id => classes.filter(c => c.vehicle).reduce((sum,c) => sum + count(id,c.id), 0));
  const total = totals[0] + totals[1];
  $("total").textContent = state ? fmt.format(total) : "—";
  lanes.forEach((id, i) => { $("share" + id).style.width = (total ? 100 * totals[i] / total : 0) + "%"; });
  setMarkup($("lane-totals"), lanes.map((id,i) => {
    const active = state?.zones.some(z => String(z.id) === id);
    const detail = !state ? "Ожидание данных" : active ? (total ? Math.round(100 * totals[i] / total) + "% проездов" : "Зона задана") : "Зона не задана";
    return '<div class="lane-row"><span class="lane-icon l' + id + '">' + ico("lane") + '</span><div><strong>' + laneName(id) + '</strong><small>' + detail + '</small></div><b>' + (state ? fmt.format(totals[i]) : "—") + '</b></div>';
  }).join(""));
  const classCount = c => count("1", c.id) + count("2", c.id);
  const top = classes.filter(c => c.vehicle && classCount(c) > 0).sort((a,b) => classCount(b) - classCount(a)).slice(0, 3);
  $("top-classes").hidden = !top.length;
  setMarkup($("top-classes"), '<h3>Чаще всего проезжали</h3>' + top.map(c =>
    '<p><span>' + ico(objectIcon(c)) + escapeText(c.name) + '</span><b>' + fmt.format(classCount(c)) + '</b></p>').join(""));
  const visible = classes.filter(c => c.vehicle || $("filter").value === "all")
    .sort((a, b) => classCount(b) - classCount(a) || a.name.localeCompare(b.name, "ru"));
  setMarkup($("class-list"), visible.map(c => {
    const a = count("1",c.id), b = count("2",c.id);
    return '<tr><td><span class="object-class"><span class="class-icon">' + ico(objectIcon(c)) + '</span>' + escapeText(c.name) + '</span></td><td>' + fmt.format(a) + '</td><td>' + fmt.format(b) + '</td><td>' + fmt.format(a+b) + '</td></tr>';
  }).join("") || '<tr><td colspan="4"><div class="empty">Ожидание данных о классах</div></td></tr>');
  const recent = state?.recent || [];
  setMarkup($("recent"), recent.slice(0, 8).map(r => {
    const c = classes.find(c => String(c.id) === String(r.class_id)) || { id: r.class_id, name: r.class_id };
    return '<div class="recent-item"><span class="class-icon">' + ico(objectIcon(c)) + '</span><div><b>' + escapeText(c.name) + '</b><small>Полоса ' + escapeText(r.lane_id) + ' · Цикл ' + escapeText(r.loop) + '</small></div><time title="Время в записи">' + clockTime(r.video_time) + '</time></div>';
  }).join("") || '<div class="empty">' + ico("clock") + '<span>' + (state ? "Проездов пока нет" : "Ожидание данных") + '</span></div>');
}
function updateEditor() {
  $("counts-panel").hidden = !!draft;
  $("editor").hidden = !draft;
  $("edit").hidden = !!draft;
  $("stage").classList.toggle("drawing", !!draft);
  $("zones").setAttribute("tabindex", draft ? "0" : "-1");
  if (!draft) return;
  const points = selectedPoints();
  document.querySelectorAll("[data-lane]").forEach(b => {
    b.setAttribute("aria-pressed", String(b.dataset.lane === selected));
    b.disabled = busy;
  });
  $("points").textContent = "Точек — " + points.length;
  $("undo").disabled = busy || history[selected].length === 0;
  $("clear").disabled = busy || points.length === 0;
  const conflict = state && state.revision !== draftRevision;
  const invalid = draft.find(z => z.points.length > 0 && z.points.length < 3);
  $("edit-error").textContent = conflict ? "Разметку изменили в другом окне. Закройте редактор и откройте его снова." : editorMessage || (invalid ? laneName(invalid.id) + " требует минимум три точки." : "");
  $("edit-error").hidden = !$("edit-error").textContent;
  $("save").disabled = !!(busy || !online || conflict || invalid);
  $("cancel").disabled = busy;
}
function render() {
  const problem = state?.status === "error";
  const label = !online ? (state ? "Связь потеряна" : "Подключение") : problem ? "Ошибка обработки" : state.status === "loading" ? "Загрузка модели" : state.paused ? "На паузе" : "Система онлайн";
  const s = $("system-state");
  s.className = "system-state " + (!online && state || problem ? "offline" : online && state.status === "ready" && !state.paused ? "online" : "");
  s.querySelector("span").textContent = label;
  $("notice").textContent = pageMessage || state?.error || "";
  $("notice").hidden = !$("notice").textContent;
  $("edit").disabled = busy || !online || !state?.width || !state?.height;
  $("edit").querySelector("span").textContent = state?.zones?.length ? "Изменить полосы" : "Разметить полосы";
  $("play").disabled = busy || !online || state?.status !== "ready";
  setIconButton($("play"), state?.paused ? "play" : "pause", state?.paused ? "Продолжить видео" : "Приостановить видео");
  $("filename").textContent = state?.video || "—";
  $("position").textContent = clockTime(state?.video_time);
  $("duration").textContent = clockTime(state?.duration);
  $("loop").textContent = "Цикл " + (state?.loop ?? "—");
  $("dimensions").textContent = state?.width ? state.width + " × " + state.height : "";
  updateEditor();
  showStats();
  updateStream();
  layoutVideo();
}
async function api(url, method = "GET", data = undefined) {
  const response = await fetch(url, { method, cache:"no-store", headers:data ? { "Content-Type":"application/json" } : {}, body:data ? JSON.stringify(data) : undefined, signal:AbortSignal.timeout(10000) });
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : body.error || "Запрос не выполнен (" + response.status + ").");
  return body;
}
async function poll() {
  const version = requestVersion;
  if (!busy) {
    try {
      const update = await api("/api/state");
      if (version === requestVersion) { state = update; online = true; }
    } catch {
      if (version === requestVersion) online = false;
    }
    render();
  }
  setTimeout(poll, 950);
}
async function mutate(url, method, data, onSuccess) {
  if (busy) return;
  busy = true;
  ++requestVersion;
  pageMessage = editorMessage = "";
  render();
  try {
    state = await api(url, method, data);
    online = true;
    if (onSuccess) onSuccess();
  } catch (error) {
    if (draft) editorMessage = "Не удалось выполнить операцию. " + error.message;
    else pageMessage = "Не удалось выполнить операцию. " + error.message;
  } finally {
    busy = false;
    render();
  }
}
function selectedPoints() { return draft.find(z => z.id === selected).points; }
function remember() {
  history[selected].push(selectedPoints().map(p => [...p]));
  if (history[selected].length > 150) history[selected].shift();
  editorMessage = "";
}
function change(changer) {
  if (!draft || busy) return;
  remember();
  changer(selectedPoints());
  draw();
  updateEditor();
}
function closeEditor() {
  draft = dragged = keyboardCursor = null;
  history = {};
  editorMessage = "";
}
$("edit").addEventListener("click", () => {
  selected = "1"; history = { "1":[], "2":[] };
  draftRevision = state.revision;
  draft = lanes.map(id => ({ id, name:laneName(id), points:(state.zones.find(z => String(z.id) === id)?.points || []).map(p => [...p]) }));
  render();
});
$("cancel").addEventListener("click", () => { closeEditor(); render(); $("edit").focus(); });
document.querySelectorAll("[data-lane]").forEach(b => b.addEventListener("click", () => {
  selected = b.dataset.lane;
  dragged = keyboardCursor = null;
  editorMessage = "";
  draw();
  updateEditor();
}));
$("undo").addEventListener("click", () => {
  if (!draft || !history[selected].length) return;
  draft.find(z => z.id === selected).points = history[selected].pop();
  editorMessage = "";
  updateEditor();
  draw();
});
$("clear").addEventListener("click", () => change(points => { points.length = 0; }));
$("save").addEventListener("click", () => mutate("/api/zones","PUT",{ revision:draftRevision, zones:draft.filter(z => z.points.length >= 3) }, closeEditor));
$("play").addEventListener("click", () => mutate("/api/playback","POST",{ paused:!state.paused }));
$("filter").addEventListener("change", showStats);
const zoneSvg = $("zones");
function position(event) {
  const box = zoneSvg.getBoundingClientRect();
  return [clamp((event.clientX - box.left) / box.width, 0, 1), clamp((event.clientY - box.top) / box.height, 0, 1)].map(n => Math.round(n * 100000) / 100000);
}
zoneSvg.addEventListener("pointerdown", event => {
  if (!draft || busy || dragged || event.button !== 0 || !event.isPrimary) return;
  keyboardCursor = null;
  const index = event.target.getAttribute("data-point");
  if (index === null) change(points => points.push(position(event)));
  else {
    dragged = { index:Number(index), id:event.pointerId, moved:false };
    zoneSvg.setPointerCapture(event.pointerId);
  }
});
zoneSvg.addEventListener("pointermove", event => {
  if (!dragged || dragged.id !== event.pointerId) return;
  if (!dragged.moved) { remember(); dragged.moved = true; }
  selectedPoints()[dragged.index] = position(event);
  draw();
  updateEditor();
});
zoneSvg.addEventListener("lostpointercapture", () => { dragged = null; });
zoneSvg.addEventListener("keydown", event => {
  if (!draft || busy) return;
  if (event.key === "Backspace") { event.preventDefault(); $("undo").click(); return; }
  if (!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","Enter"].includes(event.key)) return;
  event.preventDefault();
  if (!keyboardCursor) keyboardCursor = [.5,.5];
  const step = event.shiftKey ? .05 : .005;
  if (event.key === "Enter") change(points => points.push([...keyboardCursor]));
  if (event.key === "ArrowLeft") keyboardCursor[0] -= step;
  if (event.key === "ArrowRight") keyboardCursor[0] += step;
  if (event.key === "ArrowUp") keyboardCursor[1] -= step;
  if (event.key === "ArrowDown") keyboardCursor[1] += step;
  keyboardCursor = keyboardCursor.map(n => clamp(n, 0, 1));
  draw();
});
zoneSvg.setAttribute("aria-label", "Контуры полос. В редакторе перемещайте курсор стрелками, Enter добавляет вершину.");
if (!document.fullscreenEnabled) $("fullscreen").hidden = true;
$("fullscreen").addEventListener("click", async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await $("video-panel").requestFullscreen();
  } catch { pageMessage = "Браузер не разрешил полноэкранный режим."; render(); }
});
document.addEventListener("fullscreenchange", () => setIconButton($("fullscreen"), document.fullscreenElement ? "contract" : "expand", document.fullscreenElement ? "Свернуть видео" : "На весь экран"));
const navLinks = document.querySelectorAll("nav a");
function updateNav() {
  const statistics = $("analytics").getBoundingClientRect().top < 170 || (window.scrollY > 50 && window.innerHeight + window.scrollY >= document.body.scrollHeight - 4);
  navLinks.forEach(link => link.classList.toggle("active", link.hash === (statistics ? "#analytics" : "#monitor")));
}
window.addEventListener("scroll", updateNav, { passive:true });
render();
poll();
