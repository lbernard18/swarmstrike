# Converts a AST into sources and sinks
import ast
from ..models.sources import PYTHON_SOURCES
from ..models.sinks import PYTHON_SINKS
from ..models.ast_model import TaintFlow, Source, Sink, Generic, ASTNode
from pathlib import Path
from .globalctx import GlobalTaintContext 

class JavascriptVisitor():
    def __init__(self, filename: Path, ctx: GlobalTaintContext):
        self.filename = filename
        self.ctx = ctx
        self.taint_flows: list[TaintFlow] = []
        self.tainted: dict[str, ASTNode] = {}

    def end_clean(self):
        self.taint_flows = list(filter(lambda tf: tf.sink is not None, self.taint_flows))

    def report(self, clean=True):
        if clean:
            self.end_clean()
        print("--------------------- REPORT ---------------------")
        if not self.taint_flows:
            print("No complete taint flows found")
        for tf in self.taint_flows:
            print(tf.summary())
        print("--------------------------------------------------")
<<<<<<< HEAD
=======

    def visit(self, node):
        if node is None:
            return None

        if isinstance(node, list):
            for item in node:
                self.visit(item)
            return None

        if not hasattr(node, 'type'):
            return None

        method_name = f'visit_{node.type}'
        visitor_needed = getattr(self, method_name, self.trivial_visit)
        return visitor_needed(node)

    # For not supported node types
    def trivial_visit(self, node):
        for key, value in vars(node).items():
            if isinstance(value, list):
                for item in value:
                    if hasattr(item, 'type'):
                        self.visit(item)
            elif hasattr(value, 'type'):
                self.visit(value)
        return None

    def get_line_nb(self, node):
        if hasattr(node, 'loc') and node.loc is not None:
            return node.loc.start.line
        return 0

    # ~ visit_Name
    def visit_Identifier(self, node):
        return self.tainted.get(node.name) or self.ctx.globals.get(node.name)

    # ~ visit_Assign (see also visit_AssignmentExpression) -> 'var x = y' or 'let x = y'
    def visit_VariableDeclarator(self, node):
        tainted_node = self.visit(node.init)
        target_name = self.resolve_name(node.id)

        if not target_name:
            return None

        if tainted_node:
            target_node = Generic(
                name=target_name,
                file=self.filename,
                lineNum=self.get_line_nb(node),
                language="javascript",
                raw=node
            )
            self.tainted[target_name] = target_node
            self.ctx.add_global(target_name, target_node)
            self.propagate_flow(tainted_node, target_node)
        else:
            self.tainted.pop(target_name, None)

        return None

    # ~ visit_Assign (see also visit_VariableDeclarator) -> 'x = y'
    def visit_AssignmentExpression(self, node):
        tainted_node = self.visit(node.right)
        target_name = self.resolve_name(node.left)

        if not target_name:
            return None

        if tainted_node:
            target_node = Generic(
                name=target_name,
                file=self.filename,
                lineNum=self.get_line_nb(node),
                language="javascript",
                raw=node
            )
            self.tainted[target_name] = target_node
            self.ctx.add_global(target_name, target_node)
            self.propagate_flow(tainted_node, target_node)
        else:
            self.tainted.pop(target_name, None)

        return None

    # ~ visit_Call
    def visit_CallExpression(self, node):
        func_name = self.resolve_name(node.callee)
        if func_name:
            # print(f"Scanning function '{func_name}'")

            if func_name in JS_SOURCES:
                source = Source(
                    name=func_name,
                    file=self.filename,
                    lineNum=self.get_line_nb(node),
                    language="javascript",
                    raw=node
                )
                tf = TaintFlow(
                    source=source,
                    sink=None,
                    path=[source],
                    sanitized=False
                )
                self.taint_flows.append(tf)
                self.ctx.register_flow(tf)
                return source

        # Basically just do the same thing as in visit call in python
        for i, arg in enumerate(node.arguments):
            arg_name = self.resolve_name(arg)
            # if arg_name:
            #     print(f"Argument : {arg_name}")

            tainted_origin = self.visit(arg)
            if tainted_origin:
                # print("Tainted")
                result_node = None

                # Check if hits problematic sink
                if func_name and func_name in JS_SINKS:
                    vuln = JS_SINKS[func_name]
                    result_node = Sink(
                        name=func_name,
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node,
                        vuln_class=vuln
                    )
                else:
                    result_node = Generic(
                        name=func_name or "AnonymousCall",
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node
                    )

                # Add to global context
                if func_name and func_name in self.ctx.function_params:
                    param_names = self.ctx.function_params[func_name]
                    if i < len(param_names):
                        self.ctx.add_global(param_names[i], tainted_origin)

                self.propagate_flow(tainted_origin, result_node)

                if func_name and func_name in self.ctx.function_returns:
                    return self.ctx.function_returns[func_name]
                return result_node

        if func_name and func_name in self.ctx.function_returns:
            return self.ctx.function_returns[func_name]

        return None

    # ~ visit_Attribute
    def visit_MemberExpression(self, node):
        attribute_name = self.resolve_name(node)

        if attribute_name in JS_SOURCES:
            source = Source(
                name=attribute_name,
                file=self.filename,
                lineNum=self.get_line_nb(node),
                language="javascript",
                raw=node
            )

            tf = TaintFlow(
                source=source,
                sink=None,
                path=[source],
                sanitized=False
            )
            self.taint_flows.append(tf)
            self.ctx.register_flow(tf)
            return source

        return self.visit(node.object)

    # ~ visit_BinOp
    def visit_BinaryExpression(self, node):
        left_tainted = self.visit(node.left)
        right_tainted = self.visit(node.right)

        if not left_tainted and not right_tainted:
            return None

        binop_name = self.resolve_name(node)

        op_node = Generic(
            name=binop_name or "BinaryOp",
            file=self.filename,
            lineNum=self.get_line_nb(node),
            language="javascript",
            raw=node
        )

        if left_tainted:
            self.propagate_flow(left_tainted, op_node)
        if right_tainted:
            self.propagate_flow(right_tainted, op_node)

        return op_node

    def propagate_flow(self, from_tainted: ASTNode, to: ASTNode):
        new_flows = []
        for f in self.taint_flows:
            # We compare the last element of each tainted flow
            if f.path[-1] == from_tainted and (not isinstance(f.path[-1], Sink)):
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
        if not hasattr(node, 'type'):
            return None

        if node.type == 'Identifier':
            return node.name
        elif node.type == 'MemberExpression':
            obj_name = self.resolve_name(node.object)
            prop_name = self.resolve_name(node.property) if not node.computed else "*"
            return f"{obj_name}.{prop_name}" if obj_name else prop_name
        elif node.type == 'BinaryExpression':
            return node.operator
        return None
    
    def flows(self) -> list[TaintFlow]:
        return [f for f in self.taint_flows if f.is_complete()]

class PythonVisitor(ast.NodeVisitor):
    def __init__(self, filename: Path, ctx: GlobalTaintContext):
        self.filename = filename
        self.ctx = ctx
        self.taint_flows: list[TaintFlow] = []
        self.tainted: dict[str, ASTNode] = {}
>>>>>>> efb0dd5 (move js visitor)

    def visit_Name(self, node: ast.Name):
        return self.tainted.get(node.id) or self.ctx.globals.get(node.id)

    def visit_Assign(self, node: ast.Assign):
        tainted_node = self.visit(node.value)
        if tainted_node:
            # If we have multiple targets
            for target in node.targets:
                target_name = self.resolve_name(target)
                if not target_name: continue

                target_node = Generic(
                    name=target_name, 
<<<<<<< HEAD
<<<<<<< HEAD
=======
                    nodeType=NodeType.GENERIC, 
>>>>>>> a84ddd7 (lock in and finish up visitor code for python)
=======
>>>>>>> ee2ee5b (resolve final things)
                    file=self.filename, 
                    lineNum=node.lineno, 
                    language="python",
                    raw=target
                )
                self.tainted[target_name] = target_node
                self.ctx.add_global(target_name, target_node) # Add node to global context
                self.propagate_flow(tainted_node, target_node)
        else:
            # If we have multiple targets
            for target in node.targets:
                target_name = self.resolve_name(target)
                if not target_name: continue

                self.tainted.pop(target_name, None)
        
        # Visit children as well
        self.generic_visit(node)
        return None    

    def visit_Call(self, node: ast.Call):
        func_name = self.resolve_name(node.func)

        # First, we check if the function isn't an untrusted source
        if func_name in PYTHON_SOURCES:
            source = Source(
                name=func_name, 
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
            self.ctx.register_flow(tf)
            return source
        
        # We also check that the arguments aren't untrusted
        for i, arg in enumerate(node.args):
            tainted_origin = self.visit(arg)
            if tainted_origin:
                if func_name in PYTHON_SINKS:
                    result_node = Sink(
                        name=func_name,
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node,
                        vuln_class=PYTHON_SINKS[func_name]
                    )
                else:
                    result_node = Generic(
                        name=func_name,
<<<<<<< HEAD
<<<<<<< HEAD
=======
                        nodeType=NodeType.GENERIC,
>>>>>>> a84ddd7 (lock in and finish up visitor code for python)
=======
>>>>>>> ee2ee5b (resolve final things)
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node
                    )

                # Need to go cross-file :)      
                if func_name in self.ctx.function_params:
                    param_names = self.ctx.function_params[func_name]
                    if i < len(param_names):
                        self.ctx.add_global(param_names[i], tainted_origin)

                self.propagate_flow(tainted_origin, result_node)

                if func_name in self.ctx.function_returns:
                        return self.ctx.function_returns[func_name]
                return result_node
            
        if func_name in self.ctx.function_returns:
            return self.ctx.function_returns[func_name]

        return None
<<<<<<< HEAD
<<<<<<< HEAD
=======

    # Visit attribute
    def visit_Attribute(self, node: ast.Attribute):
        name = self.resolve_name(node)
        if name and name in PYTHON_SOURCES:
            source = Source(
                name=name,
                file=self.filename,
                lineNum=node.lineno,
                language="python",
                raw=node
            )
            tf = TaintFlow(source=source, sink=None, path=[source], sanitized=False)
            self.taint_flows.append(tf)
            self.ctx.register_flow(tf)
            return source
        return self.tainted.get(name) or self.ctx.globals.get(name)
>>>>>>> ee2ee5b (resolve final things)
    
    def visit_BinOp(self, node: ast.BinOp):
        left_tainted = self.visit(node.left)
        right_tainted = self.visit(node.right)

        if not left_tainted and not right_tainted:
            return None
        
        binop_name = self.resolve_name(node)

        op_node = Generic(
<<<<<<< HEAD
            name=binop_name,
=======
            name=self.resolve_name(node) or "BinOp",
>>>>>>> ee2ee5b (resolve final things)
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node
        )

        if left_tainted:
            self.propagate_flow(left_tainted, op_node)
        if right_tainted:
            self.propagate_flow(right_tainted, op_node)
        
        return op_node
    
    def visit_Module(self, node):
        self.generic_visit(node)

    def visit_ClassDef(self, node):
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self.generic_visit(node)

    def visit_Expr(self, node: ast.Expr):
        return self.visit(node.value)
    
    def visit_Attribute(self, node: ast.Attribute):
        attribute_name = self.resolve_name(node)

        if attribute_name in PYTHON_SOURCES:
            source = Source(
                name=attribute_name,
=======
>>>>>>> a84ddd7 (lock in and finish up visitor code for python)

    # Visit attribute
    def visit_Attribute(self, node: ast.Attribute):
        name = self.resolve_name(node)
        if name and name in PYTHON_SOURCES:
            source = Source(
                name=name,
                nodeType=NodeType.SOURCE,
                file=self.filename,
                lineNum=node.lineno,
                language="python",
                raw=node
            )
<<<<<<< HEAD

            tf = TaintFlow(
                source = source,
                sink=None,
                path = [source],
                sanitized=False
            )
            self.taint_flows.append(tf)

            return source

        return self.visit(node.value)
    
    def visit_JoinedStr(self, node: ast.JoinedStr):
        tainted = []
        safeStr = True

        value_size = len(node.values)

        for i in range(0, value_size):
            tainted_node = self.visit(node.values[i])

            if tainted_node: 
                tainted.append(tainted_node)
                safeStr = False

        if safeStr: return None

        joined_node = Generic(
            name="JoinedStr",
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node
        )

        for t in tainted:
            self.propagate_flow(t, joined_node)
        
        return joined_node
    

    def visit_FormattedValue(self, node):
        tainted_node = self.visit(node.value)
        return tainted_node
    
    def visit_Subscript(self, node):
        # The subscript is tainted if the base object is tainted
        tainted_value = self.visit(node.value)
        return tainted_value
       
=======
>>>>>>> a84ddd7 (lock in and finish up visitor code for python)
            tf = TaintFlow(source=source, sink=None, path=[source], sanitized=False)
            self.taint_flows.append(tf)
            self.ctx.register_flow(tf)
            return source
        return self.tainted.get(name) or self.ctx.globals.get(name)
    
    def visit_BinOp(self, node: ast.BinOp):
        left_tainted = self.visit(node.left)
        right_tainted = self.visit(node.right)

        if not left_tainted and not right_tainted:
            return None

        op_node = Generic(
            name=self.resolve_name(node) or "BinOp",
            nodeType=NodeType.GENERIC,
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node,
        )

        if left_tainted:
            self.propagate_flow(left_tainted, op_node)
        if right_tainted:
            self.propagate_flow(right_tainted, op_node)

        return op_node
    
    def visit_JoinedStr(self, node: ast.JoinedStr):
        tainted_parts = [
            t for t in (self.visit(v) for v in node.values) if t is not None
        ]

        if not tainted_parts:
            return None

        joined_node = Generic(
            name="JoinedStr",
            nodeType=NodeType.GENERIC,
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node,
        )

        for t in tainted_parts:
            self.propagate_flow(t, joined_node)

        return joined_node

    def visit_FormattedValue(self, node: ast.FormattedValue):
        return self.visit(node.value)
    
    def visit_Expr(self, node: ast.Expr):
        return self.visit(node.value)

    def visit_Module(self, node: ast.Module):
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self.generic_visit(node)
        
    def visit_FunctionDef(self, node: ast.FunctionDef):
        param_names = [arg.arg for arg in node.args.args]
        self.ctx.function_params[node.name] = param_names

        # This is for pass 2 multiple functions
        # Just grab all params and see if they exit, if they do copy it over to the funcdef
        for param in param_names:
            if param in self.ctx.globals:
                # Seed flow for each origin
                for tainted_origin in self.ctx.globals[param]:
                    param_node = Source(
                        name=param,
                        nodeType=NodeType.SOURCE,
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node
                    )
                    tf = TaintFlow(
                        source=tainted_origin if isinstance(tainted_origin, Source) else Source(
                            name=tainted_origin.name,
                            nodeType=NodeType.SOURCE,
                            file=tainted_origin.file,
                            lineNum=tainted_origin.lineNum,
                            language="python",
                            raw=tainted_origin.raw
                        ),
                        sink=None,
                        path=[param_node],
                        sanitized=False
                    )
                    self.taint_flows.append(tf)
                    self.tainted[param] = param_node
    
        self.generic_visit(node)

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
        elif isinstance(node, ast.Attribute):
            value_name = self.resolve_name(node.value)
            return f"{value_name}.{node.attr}" if value_name else node.attr
        elif isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                return "+"
            elif isinstance(node.op, ast.Sub):
                return "-"
            elif isinstance(node.op, ast.Mult):
                return "*"
            elif isinstance(node.op, ast.Div):
                return "/"
            else:
                return "Opp"
        else:
            #Implement the rest
            return None
        
        if isinstance(node, ast.Attribute):
            # Attributes
            prefix = self.resolve_name(node.value)
            if prefix:
                return f"{prefix}.{node.attr}"

        # Subscripts
        if isinstance(node, ast.Subscript):
            return self.resolve_name(node.value)

    # Return only flows that have reached a sink    
    def flows(self) -> list[TaintFlow]:
        return [f for f in self.taint_flows if f.is_complete()]

    
