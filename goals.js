// Editing goals. Uses $, make and formatTime from script.js.
let editing = null;      // id of the extra goal being edited
let goalState = "";      // what the goal list currently shows
let appState = "";
let mainFilled = false;

const mainForm = document.getElementById("main-form");
const extraForm = document.getElementById("extra-form");

async function send(url, body = {}) {
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    return true;
  } catch (error) {
    alert(error.message || "Couldn't save. Is app.py running?");
    return false;
  }
}

function lasting(g) {
  if (!g.days) return "";
  return g.finished ? `Finished (${g.days} days)` : `Day ${g.day} of ${g.days}, ends ${g.ends}`;
}

function showGoals(s) {
  const main = s.main_goal;
  $("challenge").textContent = main.days ? `${lasting(main)} · goal hit ${main.hit} times` : "";
  if (!mainFilled) {   // fill once, so refreshing doesn't overwrite your typing
    mainForm.elements.minutes.value = main.minutes;
    mainForm.elements.days.value = main.days;
    mainFilled = true;
  }

  const apps = JSON.stringify(s.known_apps);
  if (apps !== appState) {
    appState = apps;
    const select = $("app-select");
    const chosen = select.value;
    select.replaceChildren(select.options[0], ...s.known_apps.map((a) => {
      const option = make("option", "", `Time in ${a.name}`);
      option.value = a.key;
      return option;
    }));
    select.value = chosen;
  }

  const state = JSON.stringify(s.extra_goals);
  if (state === goalState) return;
  goalState = state;
  $("goal-list").replaceChildren(...s.extra_goals.map(goalRow));
}

function goalRow(g) {
  const item = make("li", g.done ? "done" : "");
  const box = make("input");
  box.type = "checkbox";
  box.checked = g.done;
  box.disabled = Boolean(g.app) || g.finished;   // app goals tick themselves
  box.setAttribute("aria-label", g.name);
  box.onchange = () => send(`/api/goals/${g.id}/tick`, { done: box.checked });

  const info = make("div", "goal-info");
  const timed = g.app ? `${formatTime(g.seconds)} / ${g.minutes}m today` : "";
  info.append(make("b", "", g.name), make("small", "", [timed, lasting(g)].filter(Boolean).join(" · ")));

  const edit = make("button", "btn text-btn", "Edit");
  edit.onclick = () => startEdit(g);
  const remove = make("button", "btn text-btn", "Delete");
  remove.onclick = async () => {
    if (!confirm(`Delete "${g.name}"?`)) return;
    if (await send(`/api/goals/${g.id}/delete`) && editing === g.id) stopEdit();
  };
  item.append(box, info, edit, remove);
  return item;
}

function showMinutes() {
  $("minutes-label").hidden = !$("app-select").value;
}

function startEdit(g) {
  editing = g.id;
  const f = extraForm.elements;
  f.name.value = g.name;
  f.app.value = g.app;
  f.minutes.value = g.minutes || 15;
  f.days.value = g.days;
  $("extra-title").textContent = "Edit goal";
  $("extra-save").textContent = "Save changes";
  $("extra-cancel").hidden = false;
  showMinutes();
  f.name.focus();
}

function stopEdit() {
  editing = null;
  extraForm.reset();
  $("extra-title").textContent = "Add a goal";
  $("extra-save").textContent = "Add goal";
  $("extra-cancel").hidden = true;
  showMinutes();
}

mainForm.onsubmit = async (event) => {
  event.preventDefault();
  if (await send("/api/goal", Object.fromEntries(new FormData(mainForm)))) {
    mainForm.closest("details").open = false;
  }
};

extraForm.onsubmit = async (event) => {
  event.preventDefault();
  const url = editing === null ? "/api/goals" : `/api/goals/${editing}`;
  if (await send(url, Object.fromEntries(new FormData(extraForm)))) stopEdit();
};

document.getElementById("app-select").onchange = showMinutes;
document.getElementById("extra-cancel").onclick = stopEdit;
