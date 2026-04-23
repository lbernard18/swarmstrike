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
            [f for f in self.findings if f.severity.value >= Severity.INFO],
            key=lambda f: f.severity.value,
            reverse=True,
        )