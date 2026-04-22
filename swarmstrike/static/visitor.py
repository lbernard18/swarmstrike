# Converts a AST into sources and sinks
import ast
from ..models.sources import PYTHON_SOURCES
from ..models.ast_model import TaintFlow, Source, Sink, Generic, NodeType, ASTNode
from pathlib import Path

class TaintVisitor(ast.NodeVisitor):
    def __init__(self, filename: Path):
        self.filename = filename
        self.taint_flows: list[TaintFlow] = []
        self.tainted = list[ASTNode]

    def visit_Assign(self, node: ast.Assign):
        target_name = self.resolve_name(node.targets[0])

        if not target_name: return

        if isinstance(node.value, ast.Name):
            for n in self.tainted:
                if n.name == 
                target_node = Generic(
                    name=target_name, 
                    NodeType=NodeType.GENERIC, 
                    file=self.filename, 
                    lineNum=node.lineno, 
                    language="python",
                    raw=node.targets[0]
                )
                self.tainted.add(target_node)
                self.propagate_flow(n, target_node)
    

    def visit_Call(self, node: ast.Call):
        func_name = self.resolve_name(node.func)

        if func_name in PYTHON_SOURCES:
            source = Source(name=func_name, nodeType=NodeType.SOURCE, file=self.filename)
            target_node = Generic(name=node.targets[0].id, NodeType=NodeType.GENERIC, file=self.filename)
            self.tainted.add(node.targets[0].id)
            self.taint_flows.append(TaintFlow(source=source, sink="Unknown", path=[source]))

       
    def propagate_flow(self, from_tainted: ASTNode, to: ASTNode):
        for f in self.taint_flows:
            for node in f.path:
                if node

    def resolve_name(self, node):

    
