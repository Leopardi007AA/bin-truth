const labels = {
  paper: "Paper", cardboard: "Cardboard / pizza box", carton_composite: "Beverage carton",
  glass: "Glass bottle or jar", metal_can: "Metal can or tin", plastic_bottle: "Plastic bottle",
  plastic_container: "Plastic tray / pot / tub", plastic_film_bag: "Plastic bag / film / wrapper",
  food_waste: "Food waste", battery: "Battery", textile_shoes: "Clothing / shoes",
  other_non_recyclable: "Other residual item"
};
const attributeOptions = [
  ["soiled", "Dirty, greasy or not empty?"],
  ["has_cap_or_lid", "Cap or lid still attached?"],
  ["glass_color", "Glass colour"],
  ["is_black_plastic", "Is the plastic black?"],
  ["has_metallic_layer", "Metallic layer on film?"],
];
const form = document.querySelector("#decision-form");
const citySelect = document.querySelector("#municipality");
const itemSelect = document.querySelector("#item");
const attrsRoot = document.querySelector("#attributes");
const resultRoot = document.querySelector("#result");
let cities = [];

function option(value, text) { const el = document.createElement("option"); el.value = value; el.textContent = text; return el; }
function addOptions(select, rows, emptyLabel) {
  select.replaceChildren(option("", emptyLabel));
  for (const [value, text] of rows) select.append(option(value, text));
}
function renderAttributes() {
  attrsRoot.replaceChildren();
  for (const [key, title] of attributeOptions) {
    const wrap = document.createElement("label");
    wrap.textContent = title;
    const select = document.createElement("select"); select.dataset.attribute = key;
    select.append(option("", "Unknown / not sure"));
    if (key === "glass_color") {
      for (const val of ["clear", "green", "brown", "unknown"]) select.append(option(val, val[0].toUpperCase() + val.slice(1)));
    } else {
      select.append(option("false", "No"), option("true", "Yes"));
    }
    wrap.append(select); attrsRoot.append(wrap);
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
  resultRoot.hidden = false; resultRoot.replaceChildren();
  const badge = document.createElement("span"); badge.className = "status error"; badge.textContent = "Service error";
  const p = document.createElement("p"); p.textContent = message;
  resultRoot.append(badge, p);
}
function showDecision(data) {
  resultRoot.hidden = false; resultRoot.replaceChildren();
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
      if (data.citation.source_url) { const a = document.createElement("a"); a.href = data.citation.source_url; a.target = "_blank"; a.rel = "noreferrer"; a.textContent = data.citation.source_title || "Official source"; cite.append(a); }
      resultRoot.append(cite);
    }
  } else if (data.status === "need_info") {
    const p = document.createElement("p"); p.textContent = "The answer changes depending on an attribute we do not know. Select it above, then try again."; resultRoot.append(p);
    for (const question of data.ask || []) { const li = document.createElement("p"); li.textContent = question.question_en; resultRoot.append(li); }
  } else {
    const p = document.createElement("p"); p.textContent = data.reason || "No verified local rule is available for this case. Check the official service guidance."; resultRoot.append(p);
  }
}
async function request(url, payload) {
  const response = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
  return body;
}
form.addEventListener("submit", async event => {
  event.preventDefault();
  try { showDecision(await request("/api/decide", {municipality: citySelect.value, item: itemSelect.value, attributes: collectAttributes()})); }
  catch (error) { showError(error.message); }
});
document.querySelector("#compare").addEventListener("click", async () => {
  if (!itemSelect.value) { showError("Choose an item category first."); return; }
  try {
    const rows = await request("/api/compare", {item: itemSelect.value, attributes: collectAttributes()});
    resultRoot.hidden = false; resultRoot.replaceChildren();
    const h = document.createElement("h3"); h.textContent = `Compare: ${labels[itemSelect.value] || itemSelect.value}`; resultRoot.append(h);
    for (const row of rows) {
      const block = document.createElement("div"); block.className = "cityrow";
      const name = document.createElement("div"); name.className = "cityname"; name.textContent = row.name;
      const badge = document.createElement("span"); badge.className = `status ${row.status}`; badge.textContent = row.status.replaceAll("_", " ");
      block.append(name, badge);
      if (row.bin) { const p = document.createElement("p"); p.className = "binline"; p.textContent = row.bin.label_local; block.append(p); }
      else { const p = document.createElement("p"); p.textContent = row.reason || row.ask?.map(q => q.question_en).join(" ") || "More information required."; block.append(p); }
      resultRoot.append(block);
    }
  } catch (error) { showError(error.message); }
});

(async function init() {
  renderAttributes();
  addOptions(itemSelect, Object.entries(labels), "Choose a category");
  try {
    const [cityResponse, healthResponse] = await Promise.all([fetch("/api/municipalities"), fetch("/api/health")]);
    cities = await cityResponse.json();
    addOptions(citySelect, cities.map(city => [city.slug, `${city.name} (${city.country})`]), "Choose a city");
    const health = await healthResponse.json();
    const pill = document.querySelector("#health"); pill.textContent = health.classifier_available ? "Classifier ready" : "Rules ready · no model";
    const note = document.querySelector("#model-note");
    note.textContent = health.classifier_available ? "The classifier is ready; verify the cited local rule before acting." : health.classifier_note;
  } catch (error) { document.querySelector("#health").textContent = "API unavailable"; showError(error.message); }
})();
