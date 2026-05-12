# Setup for AST/CFG and fun stuff
import ast
import enum
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# Generics
class NodeType(enum.Enum):
    """
    Every node we care about
    """
    SOURCE    = "source"   # data enters the program (user-controlled)
    SINK      = "sink"     # data leaves safely / unsafely (exec, query, etc.)
    SANITIZER = "sanitizer"  # data is cleaned / validated
    GENERIC   = "generic"    # anything else we want to track


class Severity(enum.Enum):
    """
    Criticality assigned to a completed taint flow.
        TODO: is 5 levels enough?
    """
    CRITICAL = 4
    HIGH     = 3
    MEDIUM   = 2
    LOW      = 1
    INFO     = 0

# AST Node
@dataclass(kw_only=True)
class ASTNode:
    """
    How we go about parsing the tree
    """
    name: str                   # Identifier / function name at this node
    nodeType: NodeType          # What type of node it is
    file: Path                  # Source file
    lineNum: int = 0            # Line number (defaults to 0)
    language: str = "python"    # Language its in (either python or javascript) (default to python)
    raw: Any = field(default=None, repr=False)      # The original AST node object (ast.AST or tree-sitter Node)
    metadata: dict = field(default_factory=dict)    # Extra info (e.g. {"call_args": [...]} )

    # Returns string representation (in the form "[nodeType] name @ file:lineNum")
    def __str__(self) -> str:
        return f"[{self.nodeType.value}] {self.name} @ {self.file}:{self.lineNum}"
    
    def to_dict(self) -> dict:
        return {
            "name":     self.name,
            "type":     self.nodeType.value,
            "file":     str(self.file),
            "line":     self.lineNum,
            "language": self.language,
        }

# all the AST Nodes - names are self explanatory
@dataclass(kw_only=True)
class Source(ASTNode):   
    nodeType: NodeType = field(default=NodeType.SOURCE, init=False)
    param_name: Optional[str] = None

    def to_dict(self) -> dict:
        return {**super().to_dict(), "param_name": self.param_name}

@dataclass(kw_only=True)
class Sink(ASTNode):
    nodeType: NodeType = field(default=NodeType.SINK, init=False)
    vuln_class: str = "unknown"
    severity: Severity = Severity.INFO

    def to_dict(self) -> dict:
        return {**super().to_dict(), "vuln_class": self.vuln_class}

@dataclass(kw_only=True)
class Sanitizer(ASTNode):
    nodeType: NodeType = field(default=NodeType.SANITIZER, init=False)

@dataclass(kw_only=True)
class Generic(ASTNode):
    nodeType: NodeType = field(default=NodeType.GENERIC, init=False)

# flows
@dataclass
class TaintFlow:
    # CFG Flow:
    source: Source
    sink: Sink
    path: list[ASTNode] = field(default_factory=list)
    sanitized: bool = False
    severity: Severity = Severity.INFO
    endpoint: str = "/" # the endpoint that this points to
    http_methods: list[str] = field(default_factory=list)

    # haha funny if statement move to __eq__ method
    def __eq__(self, other):
        if not isinstance(other, TaintFlow):
            return False
        return (
            self.source.file == other.source.file and
            self.source.lineNum == other.source.lineNum and
            self.sink is not None and other.sink is not None and
            self.sink.file == other.sink.file and
            self.sink.lineNum == other.sink.lineNum and
            len(self.path) == len(other.path) and
            all(a.file == b.file and a.lineNum == b.lineNum
                for a, b in zip(self.path, other.path))
        )
    
    def __hash__(self):
        return hash((
            self.source.file,
            self.source.lineNum,
            self.sink.file if self.sink is not None else None,
            self.sink.lineNum if self.sink is not None else None,
            tuple((n.file, n.lineNum) for n in self.path),
        ))

    # Sanity check if theres a source and sink
    def is_complete(self) -> bool:
        return self.sink is not None

    # Flow summary
    def summary(self):
        path = self.path
        num_nodes = len(path)
        flow = f"{self.severity.name} | {self.sink.vuln_class.upper()} | {self.sanitized}\n" \
             + f"  Source : {self.source}\n" \
             + f"  Sink   : {self.sink}\n" \
             + f"  Path   : {num_nodes} nodes\n"
        flow += f"    {path[0]}\n"
        
        for node in range(1, num_nodes - 1):
            flow += f"    {self.path[node]}\n"
        flow += f"    {self.path[num_nodes-1]}"

        return flow
    
    def to_dict(self, rel=str) -> dict:
        return {
            "severity":  self.sink.severity.name,
            "sanitized": self.sanitized,
            "endpoint":  self.endpoint,
            "http_methods": self.http_methods,
            "source":    {**self.source.to_dict(), "file": rel(self.source.file)},
            "sink":      {**self.sink.to_dict(),   "file": rel(self.sink.file)},
            "path":      [{**n.to_dict(), "file": rel(n.file)} for n in self.path],
        }