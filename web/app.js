(() => {
  "use strict";

  const MAX_BYTES = 6 * 1024 * 1024;
  const formScan = document.querySelector("#scan-form");
  const formManual = document.querySelector("#manual-form");
  const citySelect = document.querySelector("#municipality");
  const itemSelect = document.querySelector("#item");
  const compareItem = document.querySelector("#compare-item");
  const attrsRoot = document.querySelector("#attributes");
  const compareAttrsRoot = document.querySelector("#compare-attributes");
  const resultRoot = document.querySelector("#result");
  const compareResult = document.querySelector("#compare-result");
  const healthPill = document.querySelector("#health");
  const modelNote = document.querySelector("#model-note");
  const photoInput = document.querySelector("#photo-input");
  const photoPreview = document.querySelector("#photo-preview");
  const photoPreviewWrap = document.querySelector("#photo-preview-wrap");
  const abstainCard = document.querySelector("#abstain-card");
  const categoryGrid = document.querySelector("#category-grid");
  const manualPanel = document.querySelector("#manual-panel");
  const demoPanel = document.querySelector("#demo-panel");
  const demoGrid = document.querySelector("#demo-grid");
  const attributeLabels = {
    soiled: "Is it visibly dirty, greasy or not empty?",
    has_cap_or_lid: "Is the cap or lid still attached?",
    glass_color: "What colour is the glass?",
    is_black_plastic: "Is the plastic black?",
    has_metallic_layer: "Does the film or wrapper have a metallic layer?"
  };
  const demos = [
    {label: "Clean cardboard box", symbol: "▧", item: "cardboard", attributes: {soiled: false}},
    {label: "Greasy pizza box", symbol: "▤", item: "cardboard", attributes: {soiled: true}},
    {label: "Drink carton, cap on", symbol: "▯", item: "carton_composite", attributes: {has_cap_or_lid: true}},
    {label: "Clear glass jar", symbol: "◯", item: "glass", attributes: {glass_color: "clear", has_cap_or_lid: false, soiled: false}},
    {label: "Plastic bottle, cap on", symbol: "♧", item: "plastic_bottle", attributes: {has_cap_or_lid: true, is_black_plastic: false}},
    {label: "Small household battery", symbol: "▮", item: "battery", attributes: {}}
  ];

  let cities = [];
  let staticData = null;
  let apiAvailable = false;
  let classifierAvailable = false;
  let photoUrl = "";

  function restoreCity() {
    try {
      const saved = localStorage.getItem("bintruth-city");
      if (saved && [...citySelect.options].some(entry => entry.value === saved)) citySelect.value = saved;
    } catch (_) { /* local storage is optional */ }
  }

  function option(value, text) {
    const el = document.createElement("option");
    el.value = value;
    el.textContent = text;
    return el;
  }

  function addOptions(select, rows, placeholder) {
    select.replaceChildren(option("", placeholder));
    for (const [value, text] of rows) select.append(option(value, text));
  }

  function classes() {
    return staticData?.taxonomy?.classes || [];
  }

  function getItem(itemId) {
    return classes().find(entry => entry.id === itemId);
  }

  function renderAttributes(target, itemId) {
    target.replaceChildren();
    const item = getItem(itemId);
    if (!item?.attributes?.length) return;
    for (const key of item.attributes) {
      const label = document.createElement("label");
      label.className = "field";
      label.append(document.createTextNode(attributeLabels[key] || key));
      const select = document.createElement("select");
      select.dataset.attribute = key;
      select.append(option("", "Not sure / leave unanswered"));
      const spec = staticData?.taxonomy?.attributes?.[key];
      if (spec?.type === "enum") {
        for (const value of spec.values || []) select.append(option(value, value[0].toUpperCase() + value.slice(1)));
      } else {
        select.append(option("false", "No"), option("true", "Yes"));
      }
      label.append(select);
      target.append(label);
    }
  }

  function collectAttributes(target) {
    const out = {};
    for (const select of target.querySelectorAll("select[data-attribute]")) {
      if (select.value === "") continue;
      out[select.dataset.attribute] = select.value === "true" ? true : select.value === "false" ? false : select.value;
    }
    return out;
  }

  function setView(name) {
    for (const section of document.querySelectorAll(".screen")) section.hidden = section.id !== `screen-${name}`;
    for (const button of document.querySelectorAll(".tab")) {
      const active = button.dataset.view === name;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    }
  }

  function showError(message, target = resultRoot) {
    target.hidden = false;
    target.replaceChildren();
    const badge = document.createElement("span");
    badge.className = "status error";
    badge.textContent = "Could not complete this step";
    const text = document.createElement("p");
    text.textContent = message || "Please try again or choose the item manually.";
    target.append(badge, text);
  }

  async function readJson(response) {
    let body = {};
    try { body = await response.json(); } catch (_) { /* show the HTTP message below */ }
    if (!response.ok) throw new Error(body.detail || `Request failed (${response.status}).`);
    return body;
  }

  async function decide(city, item, attributes) {
    if (apiAvailable) {
      return readJson(await fetch("/api/decide", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({municipality: city, item, attributes})
      }));
    }
    const selectedCity = staticData.municipalities.find(row => row.municipality === city);
    if (!selectedCity) throw new Error("Choose a municipality from the list.");
    return window.BinTruthRules.decide(staticData, selectedCity, item, attributes);
  }

  function appendPhoto(target) {
    if (!photoUrl) return;
    const img = document.createElement("img");
    img.className = "result-photo";
    img.src = photoUrl;
    img.alt = "Selected item photo";
    target.append(img);
  }

  function renderCitation(target, citation) {
    if (!citation) return;
    const cite = document.createElement("div");
    cite.className = "cite";
    if (citation.quote_en && citation.quote_en.trim() !== citation.quote?.trim()) {
      const translationLabel = document.createElement("strong");
      translationLabel.textContent = "English translation";
      const translation = document.createElement("p");
      translation.textContent = `“${citation.quote_en}”`;
      const originalLabel = document.createElement("strong");
      originalLabel.textContent = "Original wording";
      const original = document.createElement("p");
      original.textContent = `“${citation.quote || ""}”`;
      cite.append(translationLabel, translation, originalLabel, original);
    } else if (citation.quote) {
      const quote = document.createElement("p");
      quote.textContent = `“${citation.quote}”`;
      cite.append(quote);
    }
    const page = document.createElement("p");
    page.className = "source-meta";
    page.textContent = citation.page ? `Source page ${citation.page}` : "Source record";
    cite.append(page);
    if (citation.source_url) {
      const link = document.createElement("a");
      link.href = citation.source_url;
      link.target = "_blank";
      link.rel = "noreferrer";
      link.textContent = citation.source_title || "Open official source";
      cite.append(link);
    }
    target.append(cite);
  }

  function showQuestion(data, context) {
    resultRoot.hidden = false;
    resultRoot.replaceChildren();
    appendPhoto(resultRoot);
    const badge = document.createElement("span");
    badge.className = "status need_info";
    badge.textContent = "One detail changes the answer";
    const heading = document.createElement("h2");
    heading.textContent = data.name || "Follow-up question";
    const prompt = data.ask?.[0];
    const question = document.createElement("p");
    question.className = "question-text";
    question.textContent = prompt?.question_en || "Please choose the detail that best describes the item.";
    resultRoot.append(badge, heading, question);
    if (!prompt) return;
    const choices = document.createElement("div");
    choices.className = "choice-row";
    const spec = staticData?.taxonomy?.attributes?.[prompt.attribute];
    const values = spec?.type === "enum" ? (spec.values || []).filter(value => value !== "unknown") : [false, true];
    for (const value of values) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "secondary choice";
      button.textContent = typeof value === "boolean" ? (value ? "Yes" : "No") : value[0].toUpperCase() + value.slice(1);
      button.addEventListener("click", async () => {
        button.disabled = true;
        const next = {...context.attributes, [prompt.attribute]: value};
        await runDecision(context.item, next, context.photoContext);
      });
      choices.append(button);
    }
    resultRoot.append(choices);
  }

  function showDecision(data, context = {}) {
    if (data.status === "need_info") {
      showQuestion(data, context);
      return;
    }
    resultRoot.hidden = false;
    resultRoot.replaceChildren();
    appendPhoto(resultRoot);
    const badge = document.createElement("span");
    badge.className = `status ${data.status || "unknown_rule"}`;
    badge.textContent = data.status === "ok" ? "Local rule found" : "No verified rule";
    const heading = document.createElement("h2");
    heading.textContent = data.status === "ok" ? "Here’s the local guidance" : "We don’t have a verified answer";
    const city = document.createElement("p");
    city.className = "cityname";
    city.textContent = data.name || data.municipality || "Selected municipality";
    resultRoot.append(badge, heading, city);
    if (Number.isFinite(context.photoContext?.confidence)) {
      const confidence = Math.max(0, Math.min(1, context.photoContext.confidence));
      const block = document.createElement("div");
      block.className = "confidence";
      const label = document.createElement("span");
      label.textContent = `Model confidence: ${Math.round(confidence * 100)}% · not a guarantee`;
      const meter = document.createElement("div");
      meter.className = "confidence-track";
      meter.setAttribute("role", "progressbar");
      meter.setAttribute("aria-label", "Model confidence, not a guarantee");
      meter.setAttribute("aria-valuemin", "0");
      meter.setAttribute("aria-valuemax", "100");
      meter.setAttribute("aria-valuenow", String(Math.round(confidence * 100)));
      const fill = document.createElement("span");
      fill.style.width = `${Math.round(confidence * 100)}%`;
      meter.append(fill);
      block.append(label, meter);
      resultRoot.append(block);
    }
    if (data.status === "ok" && data.bin) {
      const bin = document.createElement("div");
      bin.className = "bin-card";
      bin.style.setProperty("--bin-color", data.bin.color || "#b6ee70");
      const binLabel = document.createElement("span");
      binLabel.className = "bin-label";
      binLabel.textContent = data.bin.label_en || data.bin.label_local || data.bin.id;
      const local = document.createElement("span");
      local.className = "bin-local";
      local.textContent = data.bin.label_local && data.bin.label_local !== binLabel.textContent ? data.bin.label_local : (data.bin.stream || "");
      bin.append(binLabel, local);
      const instruction = document.createElement("p");
      instruction.className = "instruction";
      instruction.textContent = data.instruction_en || "Follow the local service guidance.";
      resultRoot.append(bin, instruction);
      renderCitation(resultRoot, data.citation);
      const compareLink = document.createElement("button");
      compareLink.type = "button";
      compareLink.className = "text-button";
      compareLink.textContent = "See how other cities handle this item";
      compareLink.addEventListener("click", () => {
        compareItem.value = context.item || itemSelect.value;
        renderAttributes(compareAttrsRoot, compareItem.value);
        for (const select of compareAttrsRoot.querySelectorAll("select[data-attribute]")) {
          if (Object.hasOwn(context.attributes || {}, select.dataset.attribute)) select.value = String(context.attributes[select.dataset.attribute]);
        }
        setView("compare");
        runCompare();
      });
      resultRoot.append(compareLink);
      const changeItem = document.createElement("button");
      changeItem.type = "button";
      changeItem.className = "text-button";
      changeItem.textContent = "Wrong item? Change";
      changeItem.addEventListener("click", () => {
        manualPanel.hidden = false;
        manualPanel.scrollIntoView({behavior: "smooth", block: "start"});
        itemSelect.focus();
      });
      resultRoot.append(changeItem);
    } else {
      const reason = document.createElement("p");
      reason.textContent = data.reason || "The local source does not establish where this item goes. Check your municipality’s official guidance.";
      resultRoot.append(reason);
    }
  }

  async function runDecision(item, attributes = {}, photoContext = null) {
    const city = citySelect.value;
    if (!city) {
      showError("Choose your municipality before checking an item.");
      return;
    }
    try {
      const data = await decide(city, item, attributes);
      showDecision(data, {item, attributes, photoContext});
      manualPanel.hidden = false;
      if (itemSelect.value !== item) itemSelect.value = item;
    } catch (error) {
      showError(error.message);
    }
  }

  function renderCategories() {
    categoryGrid.replaceChildren();
    for (const item of classes()) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "category-button";
      const title = document.createElement("strong");
      title.textContent = item.id.replaceAll("_", " ");
      const description = document.createElement("span");
      description.textContent = item.description || "Choose this item category";
      button.append(title, description);
      button.addEventListener("click", () => {
        manualPanel.hidden = false;
        itemSelect.value = item.id;
        renderAttributes(attrsRoot, item.id);
        runDecision(item.id, {});
      });
      categoryGrid.append(button);
    }
  }

  function showAbstain(message) {
    abstainCard.hidden = false;
    document.querySelector("#abstain-message").textContent = message || "No confident item label is available. Choose the category manually and continue with local rules.";
    resultRoot.hidden = true;
    renderCategories();
    abstainCard.scrollIntoView({behavior: "smooth", block: "nearest"});
  }

  async function runCompare() {
    const item = compareItem.value;
    if (!item) {
      showError("Choose an item category first.", compareResult);
      return;
    }
    try {
      const attributes = collectAttributes(compareAttrsRoot);
      let rows;
      if (apiAvailable) {
        rows = await readJson(await fetch("/api/compare", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({item, attributes})
        }));
      } else {
        rows = window.BinTruthRules.compare(staticData, item, attributes);
      }
      compareResult.hidden = false;
      compareResult.replaceChildren();
      const title = document.createElement("h2");
      title.textContent = `City guidance for ${getItem(item)?.description || item.replaceAll("_", " ")}`;
      compareResult.append(title);
      for (const row of rows) {
        const card = document.createElement("article");
        card.className = "cityrow";
        const name = document.createElement("h3");
        name.textContent = row.name || row.municipality;
        const status = document.createElement("span");
        status.className = `status ${row.status}`;
        status.textContent = row.status === "ok" ? "Local rule found" : row.status.replaceAll("_", " ");
        card.append(name, status);
        if (row.bin) {
          const bin = document.createElement("p");
          bin.className = "binline";
          bin.textContent = row.bin.label_en || row.bin.label_local || row.bin.id;
          const local = document.createElement("p");
          local.className = "bin-local";
          local.textContent = row.bin.label_local || row.bin.stream || "";
          const instruction = document.createElement("p");
          instruction.textContent = row.instruction_en || "";
          card.append(bin, local, instruction);
          renderCitation(card, row.citation);
        } else {
          const reason = document.createElement("p");
          reason.textContent = row.reason || row.ask?.[0]?.question_en || "More information is required.";
          card.append(reason);
        }
        const city = cities.find(entry => entry.slug === row.municipality || entry.municipality === row.municipality);
        if (city?.scope) {
          const scope = document.createElement("p");
          scope.className = "scope";
          scope.textContent = city.scope;
          card.append(scope);
        }
        compareResult.append(card);
      }
    } catch (error) {
      showError(error.message, compareResult);
    }
  }

  function setPhoto(file) {
    if (photoUrl) URL.revokeObjectURL(photoUrl);
    photoUrl = file ? URL.createObjectURL(file) : "";
    if (photoUrl) {
      photoPreview.src = photoUrl;
      photoPreviewWrap.hidden = false;
      abstainCard.hidden = true;
    } else {
      photoPreview.removeAttribute("src");
      photoPreviewWrap.hidden = true;
    }
  }

  async function scanPhoto(event) {
    event.preventDefault();
    const file = photoInput.files?.[0];
    if (!citySelect.value) return showError("Choose your municipality before checking a photo.");
    if (!file) return showError("Choose or take a photo first.");
    if (!new Set(["image/jpeg", "image/png", "image/webp"]).has(file.type)) return showError("This file type is not supported. Choose a JPEG, PNG or WebP image.");
    if (file.size > MAX_BYTES) return showError("This image is too large. Choose a file under 6 MB.");
    setPhoto(file);
    if (!apiAvailable || !classifierAvailable) {
      showAbstain("This public build has no verified photo model. No item was guessed; choose one of the 12 categories to get cited local guidance.");
      return;
    }
    const button = document.querySelector("#scan-button");
    button.disabled = true;
    button.textContent = "Checking photo…";
    modelNote.textContent = "The selected photo is being checked by the available model.";
    try {
      const body = new FormData();
      body.append("file", file, file.name || "photo.jpg");
      const classification = await readJson(await fetch("/api/classify", {method: "POST", body}));
      if (classification.abstain || classification.status === "abstain" || !classification.item) {
        showAbstain("The model is not confident enough to name this item. Retake the photo or choose the category manually.");
        return;
      }
      const confidence = Number.isFinite(classification.confidence) ? classification.confidence : undefined;
      const threshold = Number.isFinite(classification.threshold) ? classification.threshold : classification.tau;
      await runDecision(classification.item, {}, {confidence, threshold});
    } catch (error) {
      if (/503|unavailable/i.test(error.message)) {
        classifierAvailable = false;
        modelNote.textContent = "Photo recognition is unavailable; manual item selection remains ready.";
        showAbstain("Photo recognition is unavailable right now. No item was guessed; choose the category manually.");
      } else {
        showError(error.message);
      }
    } finally {
      button.disabled = false;
      button.textContent = "Check this photo";
    }
  }

  async function loadStaticData() {
    const script = [...document.scripts].find(entry => entry.src.endsWith("/app.js"));
    if (!script) throw new Error("Could not locate the app data file.");
    const response = await fetch(new URL("rules.json", script.src));
    if (!response.ok) throw new Error(`Could not load the local rules (${response.status}).`);
    staticData = await response.json();
    cities = staticData.municipalities.map(city => ({slug: city.municipality, municipality: city.municipality, name: city.name, country: city.country || "", scope: city.scope || ""}));
    addOptions(citySelect, cities.map(city => [city.slug, `${city.name} (${city.country})`]), "Choose a municipality");
    restoreCity();
    const categoryRows = classes().map(item => [item.id, `${item.id.replaceAll("_", " ")} — ${item.description || ""}`]);
    addOptions(itemSelect, categoryRows, "Choose an item category");
    addOptions(compareItem, categoryRows, "Choose an item category");
    apiAvailable = false;
    classifierAvailable = false;
    healthPill.textContent = "Rules ready · no photo model";
    modelNote.textContent = "Manual item selection works. This static demo has no verified photo model, so scans abstain instead of guessing.";
  }

  async function init() {
    itemSelect.addEventListener("change", () => renderAttributes(attrsRoot, itemSelect.value));
    compareItem.addEventListener("change", () => renderAttributes(compareAttrsRoot, compareItem.value));
    try {
      if (document.body.dataset.api !== "true") throw new Error("Static Pages build");
      const [cityResponse, healthResponse] = await Promise.all([fetch("/api/municipalities"), fetch("/api/health")]);
      if (!cityResponse.ok || !healthResponse.ok) throw new Error("API unavailable");
      const [apiCities, health] = await Promise.all([cityResponse.json(), healthResponse.json()]);
      cities = apiCities.map(city => ({...city, municipality: city.slug}));
      const script = [...document.scripts].find(entry => entry.src.endsWith("/app.js"));
      const rulesResponse = await fetch(new URL("rules.json", script.src));
      if (!rulesResponse.ok) throw new Error("Local taxonomy is unavailable.");
      staticData = await rulesResponse.json();
      addOptions(citySelect, cities.map(city => [city.slug, `${city.name}${city.country ? ` (${city.country})` : ""}`]), "Choose a municipality");
      restoreCity();
      const categoryRows = classes().map(item => [item.id, `${item.id.replaceAll("_", " ")} — ${item.description || ""}`]);
      addOptions(itemSelect, categoryRows, "Choose an item category");
      addOptions(compareItem, categoryRows, "Choose an item category");
      apiAvailable = true;
      classifierAvailable = health.classifier_available === true;
      healthPill.textContent = health.classifier_always_abstains ? "Pilot · always abstains" : classifierAvailable ? "Photo model loaded" : "Rules ready · no photo model";
      modelNote.textContent = health.classifier_always_abstains
        ? `${health.model_version || "The pilot model"} is loaded, but τ=${health.threshold} is an always-abstain threshold. Photo scans will not produce labels; choose manually.`
        : classifierAvailable
          ? "The photo service is available; it abstains whenever confidence is below the verified threshold."
          : `${health.classifier_note || "No verified image classifier is available."} Use manual item selection.`;
    } catch (_) {
      try { await loadStaticData(); }
      catch (error) {
        healthPill.textContent = "App data unavailable";
        modelNote.textContent = error.message || "The local rules could not be loaded.";
        showError(modelNote.textContent);
      }
    }
    renderCategories();
    if (new URLSearchParams(location.search).get("demo") === "1") {
      demoPanel.hidden = false;
      for (const demo of demos) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "demo-card";
        const symbol = document.createElement("span");
        symbol.className = "demo-symbol";
        symbol.setAttribute("aria-hidden", "true");
        symbol.textContent = demo.symbol;
        const label = document.createElement("strong");
        label.textContent = demo.label;
        button.append(symbol, label);
        button.addEventListener("click", () => {
          setView("scan");
          manualPanel.hidden = false;
          abstainCard.hidden = true;
          itemSelect.value = demo.item;
          renderAttributes(attrsRoot, demo.item);
          runDecision(demo.item, demo.attributes);
        });
        demoGrid.append(button);
      }
    }
  }

  document.querySelectorAll(".tab").forEach(button => button.addEventListener("click", () => setView(button.dataset.view)));
  citySelect.addEventListener("change", () => {
    try { if (citySelect.value) localStorage.setItem("bintruth-city", citySelect.value); } catch (_) { /* local storage is optional */ }
  });
  document.querySelector("#open-manual").addEventListener("click", () => {
    manualPanel.hidden = false;
    manualPanel.scrollIntoView({behavior: "smooth", block: "start"});
    itemSelect.focus();
  });
  document.querySelector("#retake").addEventListener("click", () => {
    photoInput.value = "";
    setPhoto(null);
    abstainCard.hidden = true;
    resultRoot.hidden = true;
    photoInput.focus();
  });
  photoInput.addEventListener("change", () => {
    const file = photoInput.files?.[0];
    if (file) setPhoto(file);
  });
  formScan.addEventListener("submit", scanPhoto);
  formManual.addEventListener("submit", event => {
    event.preventDefault();
    if (!itemSelect.value) return showError("Choose an item category first.");
    runDecision(itemSelect.value, collectAttributes(attrsRoot));
  });
  document.querySelector("#compare-button").addEventListener("click", runCompare);
  document.querySelector("#compare-item").addEventListener("change", () => renderAttributes(compareAttrsRoot, compareItem.value));
  init();
})();
