# Converts a AST into sources and sinks
import ast
from ..models.sources import PYTHON_SOURCES
from ..models.sinks import PYTHON_SINKS
from ..models.ast_model import TaintFlow, Source, Sink, Generic, NodeType, ASTNode
from pathlib import Path

class TaintVisitor(ast.NodeVisitor):
    def __init__(self, filename: Path):
        self.filename = filename
        self.taint_flows: list[TaintFlow] = []
        self.tainted: dict[str, ASTNode] = {}


    def visit_Name(self, node: ast.Name):
        return self.tainted.get(node.id)

    def visit_Assign(self, node: ast.Assign):
        tainted_node = self.visit(node.value)
        if tainted_node:
            # If we have multiple targets
            for target in node.targets:
                target_name = self.resolve_name(target)
                if not target_name: continue

                target_node = Generic(
                    name=target_name, 
                    NodeType=NodeType.GENERIC, 
                    file=self.filename, 
                    lineNum=node.lineno, 
                    language="python",
                    raw=target
                )
                self.tainted[target_name] = target_node
                self.propagate_flow(tainted_node, target_node)
        else:
            # If we have multiple targets
            for target in node.targets:
                target_name = self.resolve_name(target)
                if not target_name: continue

                self.tainted.pop(target_name, None)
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
                if func_name in PYTHON_SINKS:
                    result_node = Sink(
                        name=func_name,
                        nodeType=NodeType.SINK,
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node
                    )
                else:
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
        new_flows = []

        for f in self.taint_flows:
            #We compare the last element of each tainted flow
            if f.path[-1] == from_tainted and (not isinstance(f.path[-1], Sink)):
                    # Propagate the flow in a new TaintFlow
                    new_path = list(f.path)
                    new_path.append(to)

                    new_sink = to if isinstance(to, Sink) else f.sink

                    new_tf = TaintFlow(
                        source=f.source,
                        sink=new_sink,
                        path=new_path,
                        sanitized=f.sanitized
                    )
                    new_flows.append(new_tf)
        
        # Append all the new taint flows
        self.taint_flows.extend(new_flows)

    def resolve_name(self, node):
        if isinstance(node, ast.Name):
            return node.id
        else:
            #Implement the rest
            return None

    
