from flask import Flask, request, redirect, render_template, jsonify, Response
from datetime import datetime, timezone
from pathlib import Path
from swarmstrike.config.loader import save_config, DEFAULT_CONFIG
from swarmstrike.models.ast_model import Severity
import yaml

def format_report(r: dict) -> str:
    cwd = str(Path.cwd())
    source_dir = r.get("source_dir", "unknown").replace(cwd, ".") 
    ts = datetime.strptime(r["generated_at"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    fmt_ts = ts.strftime("%b %d %Y, %H:%M UTC")
    return source_dir, fmt_ts

app = Flask(__name__)
reports = []

effective_config = {}
reports = {}

@app.route("/")
def index():
    if not reports or len(reports) == 0:
        return render_template("index.html", error="No reports found.")

    try:
        idx = int(request.args.get("idx", 0))
        if not (0 <= idx < len(reports)):
            return redirect("/")
    except ValueError:
        idx = 0

    # Add stuff to dropdown
    r = reports[idx]
    formatted = [format_report(rep) for rep in reports]

    findings = []
    for f in r["findings"]:
        src  = f'{f["source"]["file"]}:{f["source"]["line"]}'
        sink = f'{f["sink"]["file"]}:{f["sink"]["line"]}'
        path_nodes = " -> ".join(
            f'{n["file"]}:{n["line"]} ({n["name"]})'
            for n in f["path"][1:-1]
        ) or None
        findings.append({
            "severity":   f["severity"],
            "vuln_class": f["sink"].get("vuln_class", "?"),
            "src":        src,
            "sink":       sink,
            "path_nodes": path_nodes,
            "endpoint":   f.get("endpoint", "/"),
            "sanitized":  f["sanitized"],
        })

    source_dir, fmt_ts = format_report(r)
    return render_template(
        "index.html",
        reports=reports,
        formatted=list(enumerate(formatted)),
        idx=idx,
        source_dir=source_dir,
        fmt_ts=fmt_ts,
        total=r["total"],
        findings=findings,
    )

@app.route("/config")
def config_editor():
    # Render config
    return render_template("config.html", config=effective_config)

@app.route("/config/save", methods=["POST"])
def config_save():
    # Saves config to current config path
    data = request.get_json(force=True)
    config_path = data.get("config_path") or effective_config.get("config_path")

    if not config_path:
        return jsonify({"ok": False, "error": "No config path specified. Pass 'config_path' in the request body."}), 400

    try:
        save_config(config_path, data["config"])
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    return jsonify({"ok": True, "saved_to": config_path})

from flask import Response

@app.route("/config/download", methods=["POST"])
def config_download():
    # Download config
    data = request.get_json(force=True)
    try:
        yaml_text = yaml.dump(
            data["config"],
            default_flow_style=False,
            allow_unicode=True,
        )
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    return Response(
        yaml_text,
        mimetype="application/x-yaml",
        headers={"Content-Disposition": 'attachment; filename="swarmstrike.yaml"'},
    )

def start_frontend(
        report_list: list[dict], 
        host: str = "127.0.0.1", 
        port: int = 7777,
        config: dict | None = None
    ):
    global reports, effective_config
    reports = report_list
    effective_config = config or DEFAULT_CONFIG
    for lang in ("python", "javascript"):
        if lang in effective_config.get("sinks", {}):
            effective_config["sinks"][lang] = {
                name: [vuln_class, severity.name if isinstance(severity, Severity) else severity]
                for name, (vuln_class, severity) in effective_config["sinks"][lang].items()
            }
    print()
    print(f"Starting frontend on http://{host}:{port}")
    app.run(host=host, port=port, debug=False)