import ast
from ..models.sources import PYTHON_SOURCES
from ..models.sinks import PYTHON_SINKS
from ..models.ast_model import TaintFlow, Source, Sink, Generic, NodeType, ASTNode
from pathlib import Path

# Keep track of all flows across files.
class GlobalTaintContext:
    def __init__(self):
        # Need multiple in case they have the same name
        self.globals: dict[str, list[ASTNode]] = {} 
        self.function_returns: dict[str, ASTNode] = {}
        self.function_params: dict[str, list[str]] = {}
        self.flows: list[TaintFlow] = []

    def register_flow(self, flow: TaintFlow):
        self.flows.append(flow)

    def add_global(self, name: str, node: ASTNode):
        if name not in self.globals:
            self.globals[name] = []
        self.globals[name].append(node)