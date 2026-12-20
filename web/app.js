const form = document.querySelector("#decision-form");
const citySelect = document.querySelector("#municipality");
const itemSelect = document.querySelector("#item");
const attrsRoot = document.querySelector("#attributes");
const resultRoot = document.querySelector("#result");
const healthPill = document.querySelector("#health");
const modelNote = document.querySelector("#model-note");
const attributeLabels = {
  soiled: "Dirty, greasy or not empty?",
  has_cap_or_lid: "Cap or lid still attached?",
  glass_color: "Glass colour",
  is_black_plastic: "Is the plastic black?",
  has_metallic_layer: "Does the film or wrapper have a metallic layer?"
};
let cities = [];
let staticData = null;
let apiAvailable = false;
let taxonomyClasses = [];

function option(value, text) {
  const el = document.createElement("option");
  el.value = value;
  el.textContent = text;
  return el;
}
function addOptions(select, rows, emptyLabel) {
  select.replaceChildren(option("", emptyLabel));
  for (const [value, text] of rows) select.append(option(value, text));
}
function renderAttributes() {
  attrsRoot.replaceChildren();
  const item = taxonomyClasses.find(entry => entry.id === itemSelect.value);
  if (!item || !item.attributes?.length) return;
  for (const key of item.attributes) {
    const wrap = document.createElement("label");
    wrap.textContent = attributeLabels[key] || key;
    const select = document.createElement("select");
    select.dataset.attribute = key;
    select.append(option("", "Unknown / not sure"));
    const spec = staticData?.taxonomy?.attributes?.[key];
    if (spec?.type === "enum") {
      for (const value of spec.values || []) select.append(option(value, value[0].toUpperCase() + value.slice(1)));
    } else {
      select.append(option("false", "No"), option("true", "Yes"));
    }
    wrap.append(select);
    attrsRoot.append(wrap);
  }
}
function collectAttributes() {
  const out = {};
  for (const select of attrsRoot.querySelectorAll("select")) {
    if (select.value !== "") out[select.dataset.attribute] = select.value === "true" ? true : select.value === "false" ? false : select.value;
  }
  return out;
}
function showError(message) {
  resultRoot.hidden = false;
  resultRoot.replaceChildren();
  const badge = document.createElement("span"); badge.className = "status error"; badge.textContent = "Service error";
  const p = document.createElement("p"); p.textContent = message;
  resultRoot.append(badge, p);
}
function showDecision(data) {
  resultRoot.hidden = false;
  resultRoot.replaceChildren();
  const badge = document.createElement("span"); badge.className = `status ${data.status}`; badge.textContent = data.status.replaceAll("_", " ");
  const h = document.createElement("h3"); h.textContent = data.name || data.municipality || "Result";
  resultRoot.append(badge, h);
  if (data.status === "ok") {
    const bin = document.createElement("p"); bin.className = "binline"; bin.textContent = data.bin.label_local;
    const inst = document.createElement("p"); inst.textContent = data.instruction_en;
    resultRoot.append(bin, inst);
    if (data.citation) {
      const cite = document.createElement("div"); cite.className = "cite";
      const quote = document.createElement("p"); quote.textContent = `“${data.citation.quote}” — ${data.citation.page}`;
      cite.append(quote);
      if (data.citation.source_url) {
        const a = document.createElement("a"); a.href = data.citation.source_url; a.target = "_blank"; a.rel = "noreferrer";
        a.textContent = data.citation.source_title || "Official source"; cite.append(a);
      }
      resultRoot.append(cite);
    }
  } else if (data.status === "need_info") {
    const p = document.createElement("p"); p.textContent = "The answer depends on an attribute that is not known. Select it above, then try again."; resultRoot.append(p);
    for (const question of data.ask || []) { const q = document.createElement("p"); q.textContent = question.question_en; resultRoot.append(q); }
  } else {
    const p = document.createElement("p"); p.textContent = data.reason || "No verified local rule is available for this case. Check the official service guidance."; resultRoot.append(p);
  }
}
function showComparison(rows) {
  resultRoot.hidden = false;
  resultRoot.replaceChildren();
  const itemName = taxonomyClasses.find(entry => entry.id === itemSelect.value)?.label || itemSelect.value;
  const h = document.createElement("h3"); h.textContent = `Compare: ${itemName}`; resultRoot.append(h);
  for (const row of rows) {
    const block = document.createElement("div"); block.className = "cityrow";
    const name = document.createElement("div"); name.className = "cityname"; name.textContent = row.name;
    const badge = document.createElement("span"); badge.className = `status ${row.status}`; badge.textContent = row.status.replaceAll("_", " ");
    block.append(name, badge);
    if (row.bin) {
      const p = document.createElement("p"); p.className = "binline"; p.textContent = row.bin.label_local; block.append(p);
      if (row.citation?.source_url) {
        const a = document.createElement("a"); a.href = row.citation.source_url; a.target = "_blank"; a.rel = "noreferrer";
        a.textContent = row.citation.source_title || "Official source"; block.append(a);
      }
    } else {
      const p = document.createElement("p"); p.textContent = row.reason || row.ask?.map(q => q.question_en).join(" ") || "More information required."; block.append(p);
    }
    const scope = cities.find(city => city.slug === row.municipality)?.scope;
    if (scope) { const note = document.createElement("p"); note.className = "scope"; note.textContent = scope; block.append(note); }
    resultRoot.append(block);
  }
}
async function loadStaticData() {
  const script = document.currentScript || [...document.scripts].find(item => item.src.endsWith("/app.js"));
  if (!script) throw new Error("Could not locate the app data file.");
  const response = await fetch(new URL("rules.json", script.src));
  if (!response.ok) throw new Error(`Could not load the static rules (${response.status}).`);
  staticData = await response.json();
  cities = staticData.municipalities.map(city => ({slug: city.municipality, name: city.name, country: city.country || "", scope: city.scope || ""}));
  taxonomyClasses = staticData.taxonomy.classes.map(item => ({...item, label: item.description ? `${item.id.replaceAll("_", " ")} — ${item.description}` : item.id}));
  addOptions(citySelect, cities.map(city => [city.slug, `${city.name} (${city.country})`]), "Choose a city");
  addOptions(itemSelect, taxonomyClasses.map(item => [item.id, item.label]), "Choose a category");
  healthPill.textContent = "Rules ready · no model";
  modelNote.textContent = "Manual item selection is available. Photo recognition is not active; rules are sourced but some interpretations still need team review.";
}
async function init() {
  itemSelect.addEventListener("change", renderAttributes);
  try {
    const [cityResponse, healthResponse] = await Promise.all([fetch("/api/municipalities"), fetch("/api/health")]);
    if (!cityResponse.ok || !healthResponse.ok) throw new Error("API unavailable");
    cities = await cityResponse.json();
    const health = await healthResponse.json();
    apiAvailable = true;
    taxonomyClasses = (await (async () => {
      const script = [...document.scripts].find(item => item.src.endsWith("/app.js"));
      const response = await fetch(new URL("rules.json", script.src));
      if (!response.ok) throw new Error("Static taxonomy unavailable");
      staticData = await response.json();
      return staticData.taxonomy.classes;
    })()).map(item => ({...item, label: `${item.id.replaceAll("_", " ")} — ${item.description || ""}`}));
    addOptions(citySelect, cities.map(city => [city.slug, `${city.name} (${city.country})`]), "Choose a city");
    addOptions(itemSelect, taxonomyClasses.map(item => [item.id, item.label]), "Choose a category");
    healthPill.textContent = health.classifier_available ? "Classifier ready" : "Rules ready · no model";
    modelNote.textContent = health.classifier_available ? "The classifier is available; verify the cited local rule before acting." : `${health.classifier_note} Use manual item selection.`;
  } catch (apiError) {
    apiAvailable = false;
    try { await loadStaticData(); }
    catch (staticError) {
      healthPill.textContent = "App data unavailable";
      showError(staticError.message || apiError.message);
    }
  }
  renderAttributes();
}
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (!citySelect.value || !itemSelect.value) return;
  const payload = {municipality: citySelect.value, item: itemSelect.value, attributes: collectAttributes()};
  try {
    if (apiAvailable) {
      const response = await fetch("/api/decide", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
      showDecision(body);
    } else {
      const city = staticData.municipalities.find(entry => entry.municipality === payload.municipality);
      if (!city) throw new Error("Choose a valid municipality.");
      showDecision(window.BinTruthRules.decide(staticData, city, payload.item, payload.attributes));
    }
  } catch (error) { showError(error.message); }
});
document.querySelector("#compare").addEventListener("click", async () => {
  if (!itemSelect.value) { showError("Choose an item category first."); return; }
  try {
    let rows;
    if (apiAvailable) {
      const response = await fetch("/api/compare", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({item: itemSelect.value, attributes: collectAttributes()})});
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
      rows = body;
    } else rows = window.BinTruthRules.compare(staticData, itemSelect.value, collectAttributes());
    showComparison(rows);
  } catch (error) { showError(error.message); }
});
init();
