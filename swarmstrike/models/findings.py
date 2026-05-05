from dataclasses import dataclass
from pathlib import Path
from .ast_model import TaintFlow, Severity
from datetime import datetime, timezone
import json
 
# What we find
@dataclass
class Finding:
    flow: TaintFlow
    severity: Severity = Severity.INFO

    # Convenience accessors
    @property
    def vuln_class(self):
        return self.flow.sink.vuln_class if self.flow.sink else "unknown"

    @property
    def source_file(self):
        return self.flow.source.file

    @property
    def source_line(self):
        return self.flow.source.lineNum

    @property
    def sink_file(self):
        return self.flow.sink.file if self.flow.sink else Path("unknown")

    @property
    def sink_line(self):
        return self.flow.sink.lineNum if self.flow.sink else 0

    def __str__(self):
        return  f"[{self.severity.name}] {self.vuln_class.upper()}\n" \
                + f"{self.flow.summary()}"
    
    def to_dict(self, rel=str) -> dict:
        return {"severity": self.severity.name, **self.flow.to_dict(rel)}

# Aggregated findings
class Report:
    # TODO: find better way to model this (maybe just add to vuln classes?)
    VULN_SEVERITY: dict[str, Severity] = {
        "rce":             Severity.CRITICAL,
        "cmdi":            Severity.CRITICAL,
        "sqli":            Severity.HIGH,
        "ssti":            Severity.HIGH,
        "path-traversal":  Severity.MEDIUM,
        "deserialization": Severity.MEDIUM,
        "xss":             Severity.MEDIUM,
    }

    def __init__(self):
        self.findings = []

    def to_dict(self, target_dir):
        cwd = Path.cwd()
        def rel(p):
            try:
                return str(Path(p).relative_to(cwd))
            except ValueError:
                return str(p)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return {
            "generated_at": timestamp,
            "source_dir":   str(target_dir or cwd),
            "total":        len(self.findings),
            "findings":     [f.to_dict(rel) for f in self.by_severity()],
        }

    def save(self, directory, target_dir=None):
        """
        Serialize findings to a timestamped JSON file in `directory`.
        """
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)

        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)
        payload = self.to_dict(target_dir=target_dir)
        out_path = out_dir / f"report_{payload['generated_at']}.json"
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return out_path

    def add_flow(self, flow):
        if not flow.is_complete():
            # Return if not dne
            return
        
        if flow in [f.flow for f in self.findings]:
            return

        # Add severity
        severity = self.VULN_SEVERITY.get(flow.sink.vuln_class, Severity.INFO)
        flow.severity = severity
        self.findings.append(Finding(flow=flow, severity=severity))

    # Forsee using multiple, lets do this here
    def add_flows(self, flows):
        for f in flows:
            self.add_flow(f)

    # Sort by severity
    # Only return ones over "INFO" level severity.
    def by_severity(self):
        return sorted(
            [f for f in self.findings if f.severity.value >= Severity.INFO.value],
            key=lambda f: (f.severity.value, not f.flow.sanitized, f.vuln_class), # tiebreak on name, if its sanitized
            reverse=True,
        )
    
    # Sample print
    def __str__(self):
        cwd = Path.cwd()
        def rel(p):
            try:
                return Path(p).relative_to(cwd)
            except ValueError:
                return p

        lines = []
        for f in self.by_severity():
            if f.flow.sanitized:
                lines.append(f"vuln of {f.severity.name} level | {f.vuln_class} | (Sanitized)")
            else:
                lines.append(f"vuln of {f.severity.name} level | {f.vuln_class}")

            if f.flow.endpoint:
                lines.append(f"    source: {rel(f.source_file)}:{f.source_line} | Endpoint: {f.flow.endpoint}")
            else:
                lines.append(f"    source: {rel(f.source_file)}:{f.source_line} | No endpoint found")

            
            for node in f.flow.path[1:-1]:
                lines.append(f"            {rel(node.file)}:{node.lineNum} ({node.name})")
            lines.append(f"    sink:   {rel(f.sink_file)}:{f.sink_line}")
        return "\n".join(lines)