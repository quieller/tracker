// How often the page updates (milliseconds)
const REFRESH_MS = 2000;

const $ = (id) => document.getElementById(id);

function getPreferredTheme() {
  const match = document.cookie.match(/(?:^|;\s*)theme=(light|dark)(?:;|$)/);
  return match ? match[1] : "dark";
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === "dark";
  const button = $("theme-toggle");
  const icon = $("theme-icon");
  if (button) {
    button.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
    button.setAttribute("title", dark ? "Switch to light mode" : "Switch to dark mode");
  }
  if (icon) icon.textContent = dark ? "◐" : "◑";
}

applyTheme(getPreferredTheme());

const themeToggle = $("theme-toggle");
if (themeToggle) {
  themeToggle.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next);
    const secure = location.protocol === "https:" ? "; Secure" : "";
    document.cookie = `theme=${next}; path=/; max-age=31536000; SameSite=Lax${secure}`;
  });
}

let today = null;          // date from the server, like "2026-01-31"
let selected = null;       // date clicked on the calendar
let shownMonth = null;     // Date object for the month on screen
let followToday = true;    // keep showing today when midnight passes
let previous = null;       // last summary, used to spot new achievements
let calendarState = "";    // what the calendar currently shows

// ---------- Helpers ----------
function formatTime(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (h) return `${h}h ${m}m`;
  if (m) return `${m}m`;
  return `${Math.floor(seconds)}s`;
}

// Makes an element. textContent keeps app names safe to display.
function make(tag, className = "", text = "") {
  const el = document.createElement(tag);
  el.className = className;
  el.textContent = text;
  return el;
}

async function getJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(response.status);
  return response.json();
}

const monthKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;

// ---------- Rewards ----------
function celebrate(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 4000);
}

function checkRewards(s) {
  const goalMet = s.coding_today >= s.goal_seconds;
  if (goalMet) {
    // Celebrate once per day, even if you open the page later
    let seen = null;
    try { seen = localStorage.getItem("celebrated"); } catch { }
    if (seen !== s.today) {
      celebrate(`Daily goal complete · ${s.streak}-day streak`);
      try { localStorage.setItem("celebrated", s.today); } catch { }
      return;
    }
  }
  if (previous && s.level > previous.level) celebrate(`Level ${s.level} reached`);
}

// ---------- Drawing the page ----------
function showNow(data) {
  const labels = {
    active: data.coding ? "Coding activity" : "Active application",
    idle: "Away (no mouse or keyboard input)",
    unknown: "No app detected",
    starting: "Starting…",
    stopped: "Tracker stopped. Check the terminal.",
  };
  let label = labels[data.status];
  if (data.status === "active" && data.reason) label = `Not counting: ${data.reason}`;
  if (data.status === "active" && data.coding && !data.proof_on) label += " (anti-cheat off: set PROJECT_FOLDERS)";
  $("now-label").textContent = label;
  $("now-app").textContent = data.status === "active" ? data.app : "—";
  const card = $("now-card");
  card.classList.toggle("active", data.status === "active");
  card.classList.toggle("coding", data.status === "active" && data.coding);
}

function showSummary(s) {
  const goalMet = s.coding_today >= s.goal_seconds;
  $("streak").textContent = $("pill-streak").textContent = s.streak;
  $("best").textContent = s.best_streak;
  $("pill-xp").textContent = s.xp;
  $("level").textContent = $("pill-level").textContent = s.level;
  $("flame").classList.toggle("lit", goalMet);

  $("goal-fill").style.width = `${Math.min(100, (s.coding_today / s.goal_seconds) * 100)}%`;
  $("goal-numbers").textContent = `${formatTime(s.coding_today)} / ${formatTime(s.goal_seconds)} coded today`;
  $("goal-text").textContent = goalMet
    ? "Daily goal complete"
    : `${formatTime(Math.ceil((s.goal_seconds - s.coding_today) / 60) * 60)} to go to ${s.streak ? "keep" : "start"} your streak`;

  showGoals(s);   // from goals.js

  $("xp-fill").style.width = `${(s.level_xp / s.xp_per_level) * 100}%`;
  $("xp-numbers").textContent = `${s.level_xp} / ${s.xp_per_level} XP to next level`;

  $("week").replaceChildren(...s.week.map((d) => {
    const box = make("div", `${d.done ? "done" : ""} ${d.today ? "today" : ""}`, d.label);
    box.appendChild(make("span", "", d.done ? "✓" : ""));
    return box;
  }));

  $("badges").replaceChildren(...s.badges.map((b) => {
    const box = make("div", `badge ${b.unlocked ? "unlocked" : ""}`);
    box.append(make("div", "", b.unlocked ? "✓" : "—"), make("b", "", b.name), make("small", "", b.info));
    return box;
  }));
}

async function drawCalendar() {
  const month = new Date(shownMonth);
  const marks = await getJSON(`/api/month/${monthKey(month)}`);
  if (monthKey(month) !== monthKey(shownMonth)) return; // you clicked to another month

  const state = JSON.stringify([monthKey(month), selected, marks]);
  if (state === calendarState) return;  // nothing changed
  calendarState = state;

  const firstWeekday = month.getDay();
  const daysInMonth = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  $("month-name").textContent = month.toLocaleDateString("en-US", { month: "long", year: "numeric" });

  const cells = ["S", "M", "T", "W", "T", "F", "S"].map((d) => make("small", "", d));
  for (let i = 0; i < firstWeekday; i++) cells.push(make("span"));

  for (let n = 1; n <= daysInMonth; n++) {
    const key = `${monthKey(month)}-${String(n).padStart(2, "0")}`;
    const button = make("button", `day ${marks[key] || ""}`, n);
    if (key === selected) button.classList.add("selected");
    button.onclick = () => {
      selected = key;
      followToday = key === today;
      drawCalendar();
      drawDay();
    };
    cells.push(button);
  }
  $("calendar").replaceChildren(...cells);
}

async function drawDay() {
  const day = selected;
  const data = await getJSON(`/api/day/${day}`);
  if (day !== selected) return; // you clicked another date while loading

  const nice = new Date(`${day}T00:00`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
  $("day-title").textContent = day === today ? `Today · ${nice}` : nice;
  $("day-total").textContent = data.apps.length
    ? `${formatTime(data.total)} total · ${formatTime(data.coding)} coding`
    : "No activity recorded on this day.";
  if (data.apps.length) {
    const top = data.apps[0];   // first in the list = most time
    $("top-app").textContent = `Top app: ${top.name} (${formatTime(top.seconds)})`;
  } else {
    $("top-app").textContent = "";   // nothing recorded that day
  }
  const longest = data.apps.length ? data.apps[0].seconds : 1;
  $("apps").replaceChildren(...data.apps.map((a) => {
    const item = make("li", a.coding ? "code" : "");
    const row = make("div", "row");
    row.append(make("span", "", a.name), make("small", "", formatTime(a.seconds)));
    const bar = make("div", "bar");
    const fill = make("div", "fill");
    fill.style.width = `${(a.seconds / longest) * 100}%`;
    fill.style.transition = "none";
    bar.appendChild(fill);
    item.append(row, bar);
    return item;
  }));
}

// ---------- Live updates ----------
async function update() {
  try {
    const data = await getJSON("/api/live");
    const s = data.summary;
    if (s.today !== today) {            // first load, or a new day started
      today = s.today;
      if (followToday) {
        selected = today;
        shownMonth = new Date(`${today.slice(0, 7)}-01T00:00`);
      }
    }
    showNow(data);
    showSummary(s);
    checkRewards(s);
    previous = s;
    await drawCalendar();
    if (selected === today) await drawDay();
  } catch (error) {
    $("now-label").textContent = "Can't reach the tracker. Is app.py running?";
    $("now-app").textContent = "—";
    $("now-card").classList.remove("active", "coding");
  }
  setTimeout(update, REFRESH_MS);
}

function changeMonth(step) {
  if (!shownMonth) return;
  shownMonth.setMonth(shownMonth.getMonth() + step);
  followToday = false;
  drawCalendar();
}
$("prev").onclick = () => changeMonth(-1);
$("next").onclick = () => changeMonth(1);

update();
