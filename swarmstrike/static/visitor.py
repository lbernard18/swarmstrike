# Converts a AST into sources and sinks
import ast
from ..models.sources import PYTHON_SOURCES
from ..models.ast_model import TaintFlow, Source, Sink, Generic, NodeType, ASTNode
from pathlib import Path

class TaintVisitor(ast.NodeVisitor):
    def __init__(self, filename: Path):
        self.filename = filename
        self.taint_flows: list[TaintFlow] = []
        self.tainted: list[ASTNode] = []


    def visit_Name(self, node: ast.Name):
        for n in self.tainted:
            if n.name == self.resolve_name(node):
                return n
        return None

    def visit_Assign(self, node: ast.Assign):
        # If we have multiple targets
        for target in node.targets:
            target_name = self.resolve_name(target)

            if not target_name: return

            tainted_node = self.visit(node.value)
            if tainted_node:
                target_node = Generic(
                    name=target_name, 
                    NodeType=NodeType.GENERIC, 
                    file=self.filename, 
                    lineNum=node.lineno, 
                    language="python",
                    raw=target
                )
                self.tainted.append(target_node)
                self.propagate_flow(tainted_node, target_node)
                return target_node
            
        return None    

    def visit_Call(self, node: ast.Call):
        func_name = self.resolve_name(node.func)

        # First, we check if the function isn't an untrusted source
        if func_name in PYTHON_SOURCES:
            source = Source(
                name=func_name, 
                nodeType=NodeType.SOURCE, 
                file=self.filename,
                lineNum=node.lineno,
                language="python",
                raw=node
            )
            tf = TaintFlow(
                source = source,
                sink=None,
                path = [source],
                sanitized=False
            )
            self.taint_flows.append(tf)
            return source
        
        # We also check that the arguments aren't untrusted
        for arg in node.args:
            tainted_origin = self.visit(arg)
            if tainted_origin:
                result_node = Generic(
                    name=func_name,
                    nodeType=NodeType.GENERIC,
                    file=self.filename,
                    lineNum=node.lineno,
                    language="python",
                    raw=node
                )

                self.propagate_flow(tainted_origin, result_node)
                return result_node
        
        return None

       
    def propagate_flow(self, from_tainted: ASTNode, to: ASTNode):
        for f in self.taint_flows:
            for node in f.path:
                if node.name == from_tainted.name:
                    # Propagate the flow
                    f.path.append(to)

    def resolve_name(self, node):
        if isinstance(node, ast.Name):
            return node.id
        else:
            return "Not implemented yet"

    
