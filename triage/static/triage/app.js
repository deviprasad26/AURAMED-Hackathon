const form = document.querySelector("#triageForm");
const note = document.querySelector("#note");
const resultPanel = document.querySelector("#resultPanel");
const sampleBtn = document.querySelector("#sampleBtn");
const clearBtn = document.querySelector("#clearBtn");

const sample = "62M crushing chest pain for 25 minutes, sweating and dizzy. BP 86/58, HR 138, SpO2 89. Pain 9/10 and shortness of breath.";

function escapeHTML(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function getCookie(name) {
  return document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`))
    ?.split("=")[1];
}

function listItems(items) {
  if (!items || items.length === 0) return "<span>None detected</span>";
  return items.map((item) => `<span>${escapeHTML(item)}</span>`).join("");
}

function vitalRows(vitals) {
  const entries = Object.entries(vitals || {});
  if (entries.length === 0) return "<p>No vitals detected.</p>";
  return entries
    .map(([name, vital]) => `<div><span>${escapeHTML(name)}</span><strong>${escapeHTML(vital.value)}</strong><small>${escapeHTML(vital.label)}</small></div>`)
    .join("");
}

function renderResult(data) {
  const priority = data.priority.toLowerCase();
  resultPanel.innerHTML = `
    <div class="panel-head">
      <h2>AI Clinical Summary</h2>
      <span class="badge ${priority}">${data.priority}</span>
    </div>
    <div class="result-body">
      <div class="score-line">
        <div>
          <p class="eyebrow">Triage score</p>
          <h2>${escapeHTML(data.recommended_action)}</h2>
        </div>
        <span class="score-ring ${priority}">${escapeHTML(data.score)}</span>
      </div>
      <p>${escapeHTML(data.summary)}</p>
      <h2>Extracted vitals</h2>
      <div class="vital-list">${vitalRows(data.vitals)}</div>
      <h2>Risk signals</h2>
      <div class="chip-list">${listItems(data.risks)}</div>
      <h2>Differential prompts</h2>
      <ul class="clean-list">${data.differential.map((item) => `<li>${escapeHTML(item)}</li>`).join("")}</ul>
    </div>
  `;
}

form?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = JSON.stringify({ note: note.value });
  resultPanel.innerHTML = '<div class="empty-state"><span>...</span><h2>Analyzing</h2><p>Extracting vitals, symptoms, and priority score.</p></div>';

  const response = await fetch("/api/analyze/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": getCookie("csrftoken"),
    },
    body,
  });

  const data = await response.json();
  if (!response.ok) {
    resultPanel.innerHTML = `<div class="empty-state"><span>!</span><h2>Need a note</h2><p>${escapeHTML(data.error)}</p></div>`;
    return;
  }
  renderResult(data);
});

sampleBtn?.addEventListener("click", () => {
  note.value = sample;
  note.focus();
});

clearBtn?.addEventListener("click", () => {
  note.value = "";
  resultPanel.innerHTML = '<div class="empty-state"><span>AI</span><h2>Clinical summary will appear here</h2><p>Priority score, extracted vitals, risks, and recommended next action.</p></div>';
});
