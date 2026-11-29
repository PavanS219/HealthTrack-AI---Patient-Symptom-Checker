"use strict";

const ERR_NO_SYMPTOMS = "Please enter at least one symptom";
const ERR_CANNOT_PREDICT = "Unable to predict conditions at this time";
const ERR_SAVE = "Could not save this result. Please try again.";
const COMMON_SYMPTOMS = ["fever", "cough", "headache", "sore throat", "fatigue", "nausea", "runny nose"];
const VIEWS = { check: "view-check", results: "view-results", saved: "view-saved" };

// Everything the page remembers while it is open.
const state = { symptoms: [], result: null, saved: false };

const $ = (id) => document.getElementById(id);
const readable = (name) => name.replace(/_/g, " ");
const percent = (value) => (value * 100).toFixed(1) + "%";

function showError(element, message) {
  element.textContent = message; // textContent (not innerHTML) keeps user text safe
  element.hidden = false;
}

function hideError(element) {
  element.textContent = "";
  element.hidden = true;
}

// Calls the backend. Throws an Error whose message is safe to show the user.
async function api(path, options, fallbackMessage) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (err) {
    throw new Error("Could not reach the server. Please make sure the app is running.");
  }
  let data = null;
  try {
    data = await response.json();
  } catch (err) {
    data = null;
  }
  if (!response.ok) {
    throw new Error((data && data.error) || fallbackMessage);
  }
  return data;
}

const postJson = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

// ---------------------------------------------------------------- check page
function addSymptoms(text) {
  text.split(/[,;\n]+/)
    .map((item) => item.trim().toLowerCase())
    .filter(Boolean)
    .forEach((item) => {
      if (!state.symptoms.includes(item)) state.symptoms.push(item);
    });
  renderChips();
}

function renderChips() {
  const list = $("chips");
  list.replaceChildren();
  state.symptoms.forEach((symptom) => {
    const item = document.createElement("li");
    item.className = "pill";
    const label = document.createElement("span");
    label.textContent = symptom;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Remove " + symptom);
    remove.addEventListener("click", () => {
      state.symptoms = state.symptoms.filter((s) => s !== symptom);
      renderChips();
    });
    item.append(label, remove);
    list.append(item);
  });
  $("chips-empty").hidden = state.symptoms.length > 0;
}

function renderCommonSymptoms() {
  COMMON_SYMPTOMS.forEach((symptom) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "pill";
    button.textContent = symptom.charAt(0).toUpperCase() + symptom.slice(1);
    button.addEventListener("click", () => addSymptoms(symptom));
    $("common").append(button);
  });
}

async function loadSuggestions() {
  try {
    const data = await api("/api/symptoms", undefined, "");
    data.symptoms.forEach((symptom) => {
      const option = document.createElement("option");
      option.value = symptom;
      $("symptom-list").append(option);
    });
  } catch (err) {
    // Suggestions are optional, so the page works without them.
  }
}

function addFromInput() {
  const input = $("symptom-input");
  if (input.value.trim()) addSymptoms(input.value);
  input.value = "";
}

async function onSubmit(event) {
  event.preventDefault();
  addFromInput(); // text still in the box counts as a symptom
  hideError($("form-error"));

  if (state.symptoms.length === 0) {
    showError($("form-error"), ERR_NO_SYMPTOMS);
    return;
  }

  const button = $("submit-btn");
  button.disabled = true;
  button.textContent = "Checking…";
  try {
    state.result = await api("/api/predict", postJson({ symptoms: state.symptoms }), ERR_CANNOT_PREDICT);
    state.saved = false;
    location.hash = "#/results";
  } catch (err) {
    showError($("form-error"), err.message);
  } finally {
    button.disabled = false;
    button.textContent = "Check conditions";
  }
}

// ---------------------------------------------------------------- results page
function renderResults() {
  const result = state.result;
  if (!result) {
    location.hash = "#/check";
    return;
  }
  $("matched").textContent = "Based on: " + result.matched_symptoms.map(readable).join(", ");
  const unknown = $("unrecognized");
  if (result.unrecognized_symptoms.length > 0) {
    unknown.hidden = false;
    unknown.textContent = "Not recognised (ignored): " + result.unrecognized_symptoms.join(", ");
  } else {
    unknown.hidden = true;
  }

  const list = $("predictions");
  list.replaceChildren();
  result.predictions.forEach((prediction) => {
    const item = document.createElement("li");
    const head = document.createElement("div");
    head.className = "pred-head";
    const name = document.createElement("span");
    name.textContent = prediction.condition;
    const score = document.createElement("strong");
    score.textContent = percent(prediction.confidence);
    head.append(name, score);

    const track = document.createElement("div");
    track.className = "bar-track";
    track.setAttribute("aria-hidden", "true");
    const fill = document.createElement("div");
    fill.style.width = Math.max(prediction.confidence * 100, 1) + "%";
    track.append(fill);

    item.append(head, track);
    list.append(item);
  });

  hideError($("results-error"));
  $("save-btn").disabled = state.saved;
  $("save-btn").textContent = state.saved ? "Saved" : "Save result";
  $("save-status").textContent = state.saved ? "Saved. You can find it under Saved results." : "";
}

async function onSave() {
  const button = $("save-btn");
  hideError($("results-error"));
  button.disabled = true;
  try {
    await api("/api/results", postJson({
      symptoms: state.result.matched_symptoms,
      predictions: state.result.predictions,
    }), ERR_SAVE);
    state.saved = true;
    renderResults();
  } catch (err) {
    showError($("results-error"), err.message);
    button.disabled = false;
  }
}

// ---------------------------------------------------------------- saved page
async function loadSaved() {
  const list = $("saved-list");
  list.replaceChildren();
  hideError($("saved-error"));
  $("saved-empty").hidden = true;
  try {
    const data = await api("/api/results", undefined, "Could not load saved results.");
    $("saved-empty").hidden = data.results.length > 0;
    data.results.forEach((saved) => {
      const item = document.createElement("li");
      const top = saved.predictions[0];
      const title = document.createElement("strong");
      title.textContent = top.condition + " (" + percent(top.confidence) + ")";
      const when = document.createElement("small");
      when.textContent = new Date(saved.created_at).toLocaleString();
      const symptoms = document.createElement("small");
      symptoms.textContent = "Symptoms: " + saved.symptoms.map(readable).join(", ");
      item.append(title, when, symptoms);
      list.append(item);
    });
  } catch (err) {
    showError($("saved-error"), err.message);
  }
}

// ---------------------------------------------------------------- routing
function route() {
  const requested = location.hash.replace(/^#\/?/, "") || "check";
  const view = VIEWS[requested] ? requested : "check";
  Object.keys(VIEWS).forEach((name) => {
    $(VIEWS[name]).hidden = name !== view;
  });
  document.querySelectorAll("[data-nav]").forEach((link) => {
    link.classList.toggle("active", link.dataset.nav === view);
  });
  if (view === "results") renderResults();
  if (view === "saved") loadSaved();
}

function init() {
  $("symptom-form").addEventListener("submit", onSubmit);
  $("add-btn").addEventListener("click", () => {
    addFromInput();
    $("symptom-input").focus();
  });
  $("symptom-input").addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      addFromInput();
    }
  });
  $("save-btn").addEventListener("click", onSave);
  window.addEventListener("hashchange", route);

  renderCommonSymptoms();
  renderChips();
  loadSuggestions();
  route();
}

init();
