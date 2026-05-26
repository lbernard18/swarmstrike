/* Config page -- only runs when CONFIG is defined (config.html injects it). */
if (typeof CONFIG !== "undefined") {

  function sourcesToLines(obj) {
    if (!obj) return "";
    if (Array.isArray(obj)) return obj.join("\n");
    return Object.entries(obj).map(([k, v]) => `${k}: ${v}`).join("\n");
  }

  function sinksToLines(obj) {
    if (!obj) return "";
    if (Array.isArray(obj)) return obj.join("\n");
    return Object.entries(obj).map(([k, v]) =>
      `${k}: ${Array.isArray(v) ? v.join(", ") : v}`
    ).join("\n");
  }

  function sanitizersToLines(obj) {
    if (!obj) return "";
    if (Array.isArray(obj)) return obj.join("\n");
    return Object.entries(obj).map(([k, v]) =>
      `${k}: ${Array.isArray(v) ? v.join(", ") : v}`
    ).join("\n");
  }

  function flowRulesToLines(obj) {
    if (!obj) return "";
    if (Array.isArray(obj)) return obj.length ? JSON.stringify(obj, null, 2) : "";
    return Object.entries(obj).map(([k, v]) => `${k}: ${v}`).join("\n");
  }

  function linesToDict(text, splitValue) {
    const out = {};
    for (const line of text.split("\n")) {
      const colon = line.indexOf(":");
      if (colon === -1) continue;
      const key = line.slice(0, colon).trim();
      const val = line.slice(colon + 1).trim();
      if (!key) continue;
      out[key] = splitValue
        ? val.split(",").map(p => p.trim()).filter(Boolean)
        : val;
    }
    return out;
  }

  function el(id) { return document.getElementById(id); }

  function resetToLoaded() {
    const c = CONFIG;
    el("dynamic_enabled").checked = c.dynamic_testing?.enabled ?? true;
    el("compose_file").value       = c.dynamic_testing?.compose_file ?? "";
    el("dynamic_port").value       = c.dynamic_testing?.port ?? "";
    el("webapp_port").value        = c.webapp_port ?? 7777;
    el("output_dir").value         = c.output_dir ?? "./output/";
    el("import_results").value     = c.import_results ?? "./output/";
    el("sources_python").value     = sourcesToLines(c.sources?.python);
    el("sources_js").value         = sourcesToLines(c.sources?.javascript);
    el("sinks_python").value       = sinksToLines(c.sinks?.python);
    el("sinks_js").value           = sinksToLines(c.sinks?.javascript);
    el("sanitizers_python").value  = sanitizersToLines(c.sanitizers?.python);
    el("sanitizers_js").value      = sanitizersToLines(c.sanitizers?.javascript);
    el("flow_rules").value         = flowRulesToLines(c.flow_detection_rules);
    el("config_path").value        = c.config_path ?? "";
  }

  function buildConfig() {
    return {
      dynamic_testing: {
        enabled:      el("dynamic_enabled").checked,
        compose_file: el("compose_file").value.trim() || null,
        port:         el("dynamic_port").value ? Number(el("dynamic_port").value) : null,
      },
      webapp_port:          Number(el("webapp_port").value) || 7777,
      output_dir:           el("output_dir").value.trim(),
      import_results:       el("import_results").value.trim(),
      sources: {
        python:     linesToDict(el("sources_python").value, false),
        javascript: linesToDict(el("sources_js").value, false),
      },
      sinks: {
        python:     linesToDict(el("sinks_python").value, true),
        javascript: linesToDict(el("sinks_js").value, true),
      },
      sanitizers: {
        python:     linesToDict(el("sanitizers_python").value, true),
        javascript: linesToDict(el("sanitizers_js").value, true),
      },
      flow_detection_rules: linesToDict(el("flow_rules").value, false),
    };
  }

  async function saveToPath() {
    const config_path = el("config_path").value.trim();
    const status = el("status");
    if (!config_path) {
      status.textContent = "Error: no config path set. Use Download instead.";
      return;
    }
    status.textContent = "Saving...";
    try {
      const res  = await fetch("/config/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ config_path, config: buildConfig() }),
      });
      const json = await res.json();
      status.textContent = json.ok ? `Saved to ${json.saved_to}` : `Error: ${json.error}`;
    } catch (e) {
      status.textContent = `Network error: ${e}`;
    }
  }

  function saveAsDownload() {
    const status = el("status");
    status.textContent = "Preparing download...";
    fetch("/config/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config: buildConfig() }),
    })
    .then(res => {
      if (!res.ok) return res.json().then(j => { throw new Error(j.error); });
      return res.blob();
    })
    .then(blob => {
      const url = URL.createObjectURL(blob);
      const a = Object.assign(document.createElement("a"), { href: url, download: "swarmstrike.yaml" });
      a.click();
      URL.revokeObjectURL(url);
      status.textContent = "Downloaded.";
    })
    .catch(e => { status.textContent = `Error: ${e.message}`; });
  }

  window.saveToPath = saveToPath;
  window.saveAsDownload = saveAsDownload;

  resetToLoaded();
}