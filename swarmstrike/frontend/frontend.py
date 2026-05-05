from flask import Flask, request, redirect
from datetime import datetime, timezone
from pathlib import Path

def format_report(r: dict) -> str:
    cwd = str(Path.cwd())
    source_dir = r.get("source_dir", "unknown").replace(cwd, ".") 
    ts = datetime.strptime(r["generated_at"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    fmt_ts = ts.strftime("%b %d %Y, %H:%M UTC")
    return f"{source_dir} | tested at {fmt_ts}"

app = Flask(__name__)
reports = []

@app.route("/")
def index():
    if not reports or len(reports) == 0:
        return "<h2>No reports found.</h2>", 404

    try:
        idx = int(request.args.get("idx", 0))
        if idx >= len(reports):
            return redirect("/")
    except ValueError:
        idx = 0

    # Add stuff to dropdown
    r = reports[idx]
    options = "\n".join(
        f'<option value="{i}" {"selected" if i == idx else ""}>{format_report(rep)}</option>'
        for i, rep in enumerate(reports)
    )

    # Add each table to the thing
    rows = []
    for f in r["findings"]:
        src  = f'{f["source"]["file"]}:{f["source"]["line"]}'
        sink = f'{f["sink"]["file"]}:{f["sink"]["line"]}'
        path_nodes = " -> ".join(
            f'{n["file"]}:{n["line"]} ({n["name"]})'
            for n in f["path"][1:-1]
        ) or "-"
        rows.append(f"""
        <tr>
            <td><b>{f["severity"]}</b></td>
            <td>{f["sink"].get("vuln_class", "?")}</td>
            <td>{src}</td>
            <td>{sink}</td>
            <td style="font-size:0.85em">{path_nodes}</td>
            <td>{f.get("endpoint", "/")}</td>
            <td>{"(sanitized)" if f["sanitized"] else ""}</td>
        </tr>""")

    rows_html = "\n".join(rows) or "<tr><td colspan=7>No findings.</td></tr>"

    # I think? this works.
    return f"""
    <html><body>
    <h2>SwarmStrike Reports</h2>
    <form method="GET" action="/">
        <select name="idx" onchange="this.form.submit()">
            {options}
        </select>
    </form>
    <hr>
    <h3>{format_report(r)} - {r["total"]} findings</h3>
    <table border="1" cellpadding="4" cellspacing="0">
        <tr>
            <th>Severity</th><th>Vuln Class</th><th>Source</th>
            <th>Sink</th><th>Path</th><th>Endpoint</th><th>Sanitized</th>
        </tr>
        {rows_html}
    </table>
    </body></html>
    """

def start_frontend(report_list: list[dict], host: str = "127.0.0.1", port: int = 5000):
    global reports
    reports = report_list
    print(f"Starting frontend on http://{host}:{port}")
    app.run(host=host, port=port, debug=False)