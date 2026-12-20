/* Browser/Node implementation kept in parity with backend/app/rules_engine.py. */
(function (root) {
  "use strict";

  const QUESTIONS = {
    soiled: "Is it visibly dirty, greasy, or not empty?",
    has_cap_or_lid: "Does it still have its cap or lid?",
    glass_color: "What colour is the glass?",
    is_black_plastic: "Is the plastic black?",
    has_metallic_layer: "Does the plastic film or wrapper have a metallic layer?"
  };

  function matches(rule, attrs) {
    return !Object.entries(rule.when || {}).some(([key, value]) => Object.hasOwn(attrs, key) && attrs[key] !== value);
  }

  function decide(data, city, item, attributes = {}) {
    const attrs = Object.fromEntries(Object.entries(attributes || {}).filter(([, value]) => value !== null && value !== ""));
    const allowed = data.taxonomy?.attributes || {};
    const invalid = Object.keys(attrs).filter(key => !Object.hasOwn(allowed, key));
    if (invalid.length) throw new Error(`unknown attribute(s): ${invalid.sort().join(", ")}`);

    const candidates = [
      ...(city.rules || []).filter(rule => rule.item === item && matches(rule, attrs)).map(rule => ({rule, isUnknown: false})),
      ...(city.unknown_rules || []).filter(rule => rule.item === item && matches(rule, attrs)).map(rule => ({rule, isUnknown: true}))
    ];
    const unknown = (rule, reason) => ({
      status: "unknown_rule", bin: null,
      instruction_en: "Check the local waste-service guidance for this item.",
      citation: null, reason: rule?.reason || reason, ask: []
    });
    const addCity = result => ({...result, municipality: city.municipality, name: city.name});
    if (!candidates.length) return addCity(unknown(null, `No documented rule for ${item} in ${city.name}.`));

    const outcome = ({rule, isUnknown}) => isUnknown ? "unknown_rule" : String(rule.bin);
    const outcomes = [...new Set(candidates.map(outcome))];
    if (outcomes.length > 1) {
      const missing = [...new Set(candidates.flatMap(({rule}) => Object.keys(rule.when || {})).filter(key => !Object.hasOwn(attrs, key)))].sort();
      if (!missing.length) return addCity(unknown(null, `Conflicting rules for ${item} in ${city.name}; review the registry.`));
      return addCity({
        status: "need_info", bin: null, instruction_en: "", citation: null,
        reason: "The destination depends on an attribute that is not known yet.",
        ask: missing.map(attribute => ({attribute, question_en: QUESTIONS[attribute]}))
      });
    }

    const selected = candidates.reduce((best, candidate) =>
      Object.keys(candidate.rule.when || {}).length > Object.keys(best.rule.when || {}).length ? candidate : best
    );
    if (selected.isUnknown) return addCity(unknown(selected.rule, "The reviewed sources do not establish a destination for this case."));

    const citation = {...(selected.rule.citation || {})};
    const source = (city.sources || []).find(entry => entry.id === citation.doc) || {};
    citation.source_url = source.url ?? null;
    citation.source_title = source.title ?? null;
    return addCity({
      status: "ok", bin: {id: selected.rule.bin, ...city.bins[selected.rule.bin]},
      instruction_en: selected.rule.instruction_en || "", citation, reason: null, ask: []
    });
  }

  function compare(data, item, attributes = {}) {
    return [...data.municipalities]
      .sort((a, b) => a.municipality < b.municipality ? -1 : a.municipality > b.municipality ? 1 : 0)
      .map(city => decide(data, city, item, attributes));
  }

  const api = {decide, compare};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.BinTruthRules = api;
})(typeof window !== "undefined" ? window : globalThis);
