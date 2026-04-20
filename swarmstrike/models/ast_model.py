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

# all the AST Nodes
class Source(ASTNode):   
    pass

class Sink(ASTNode):
    pass

class Sanitizer(ASTNode):
    pass

class Generic(ASTNode):
    pass

# flows
class TaintFlow:
    pass


