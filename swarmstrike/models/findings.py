from dataclasses import dataclass, field
from pathlib import Path
from .ast_model import TaintFlow, Severity
 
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

    def add_flow(self, flow):
        if not flow.is_complete():
            # Return if not dne
            return
<<<<<<< HEAD
<<<<<<< HEAD
        
        if flow in [f.flow for f in self.findings]:
            return
=======
>>>>>>> dd0579e (reporting stage 1)
=======
        
        # Really shitty implementaiton but we deduplicate if weve found the same flow already
        for existing in self.findings:
            if (existing.flow.source.file == flow.source.file and
                existing.flow.source.lineNum == flow.source.lineNum and
                existing.flow.sink.file == flow.sink.file and
                existing.flow.sink.lineNum == flow.sink.lineNum and
                len(existing.flow.path) == len(flow.path) and
                all(a.file == b.file and a.lineNum == b.lineNum 
                    for a, b in zip(existing.flow.path, flow.path))):
                # The worlds shittiest if statement, dont judge me - Jono
                return
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)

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
<<<<<<< HEAD
<<<<<<< HEAD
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
=======
            [f for f in self.findings if f.severity.value >= Severity.INFO],
            key=lambda f: f.severity.value,
            reverse=True,
        )
>>>>>>> dd0579e (reporting stage 1)
=======
            [f for f in self.findings if f.severity.value >= Severity.INFO.value],
            key=lambda f: (f.severity.value, f.vuln_class), # tiebreak on name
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
            lines.append(f"vuln of {f.severity.name} level {f.vuln_class}")
            lines.append(f"    source: {rel(f.source_file)}:{f.source_line}")
            for node in f.flow.path[1:-1]:
                lines.append(f"            {rel(node.file)}:{node.lineNum} ({node.name})")
            lines.append(f"    sink:   {rel(f.sink_file)}:{f.sink_line}")
        return "\n".join(lines)
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)
