# Converts a AST into sources and sinks
import ast
import sys
from ..models.sources import PYTHON_SOURCES
from ..models.sinks import PYTHON_SINKS
from ..models.sanitizers import PYTHON_SANITIZERS
from ..models.ast_model import TaintFlow, Source, Sink, Generic, ASTNode, Sanitizer
from pathlib import Path
from .globalctx import GlobalTaintContext 

class PythonVisitor(ast.NodeVisitor):
    def __init__(self, filename: Path, ctx: GlobalTaintContext, sources=PYTHON_SOURCES, sinks=PYTHON_SINKS, sanitizers=PYTHON_SANITIZERS):
        self.filename = filename
        self.ctx = ctx
        self.taint_flows: list[TaintFlow] = []
        self.tainted: dict[str, ASTNode] = {}
        self.import_aliases: dict[str, str] = {}
        self.sources = sources
        self.sinks = sinks
        self.sanitizers = sanitizers

        # Hacky but i also did the same thing in 401 lmao
        self.current_endpoint: str | None = None
        self.current_methods: list[str] = []

    def visit_Name(self, node: ast.Name):
        return self.tainted.get(node.id) or self.ctx.globals.get(node.id)
    
    def visit_Tuple(self, node: ast.Tuple):
        # Return a list of the evaluated elements inside the tuple
        return [self.visit(elt) for elt in node.elts]

    def visit_Assign(self, node: ast.Assign):
        if isinstance(node.value, ast.Tuple):
            values = self.visit(node.value)
        else:
            values = [self.visit(node.value)]

        # Flatten targets if we have multiple assignments
        flat_targets = []
        for target in node.targets:
            flat_targets.extend(self.extract_target_names(target))

        for i, target in enumerate(flat_targets):
            target_name = self.resolve_name(target)
            if not target_name: continue

            tainted_node = values[i] if i < len(values) else None

            if tainted_node:
                target_node = Generic(
                    name=target_name, 
                    file=self.filename, 
                    lineNum=node.lineno, 
                    language="python",
                    raw=target
                )
                self.tainted[target_name] = target_node
                self.ctx.add_global(target_name, target_node) # Add node to global context
                self.propagate_flow(tainted_node, target_node)
            else:
                self.tainted.pop(target_name, None)
        
        # Visit children as well
        self.generic_visit(node)
        return None    

    def visit_Call(self, node: ast.Call):
        func_name = self.resolve_name(node.func)

        # First, we check if the function isn't an untrusted source
        if func_name in self.sources:
            param_name = None
            if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
                if node.args and isinstance(node.args[0], ast.Constant):
                    param_name = node.args[0].value
                    self.ctx.add_endpoint_param(self.current_endpoint, param_name)

            source = Source(
                name=func_name, 
                file=self.filename,
                lineNum=node.lineno,
                language="python",
                raw=node,
                param_name=param_name
            )
            tf = TaintFlow(
                source = source,
                sink=None,
                path = [source],
                sanitized=False,
                endpoint=self.current_endpoint,
                http_methods=self.current_methods
            )
            self.taint_flows.append(tf)
            return source
        
        # We also check that the arguments aren't untrusted
        for i, arg in enumerate(node.args):
            tainted_origin = self.visit(arg)
            if tainted_origin:
                if func_name in self.sinks:
                    vuln_class, severity = self.sinks[func_name]
                    result_node = Sink(
                        name=func_name,
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node,
                        vuln_class=vuln_class,
                        severity=severity,
                    )
                elif func_name in self.sanitizers:
                    result_node = Sanitizer(
                        name=func_name,
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node
                    )
                else:
                    result_node = Generic(
                        name=func_name,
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
                        already_seen = self.ctx.add_global(param_names[i], tainted_origin)
                        if not already_seen and self.current_endpoint:
                            self.ctx.param_endpoint.setdefault(param_names[i], []).append(self.current_endpoint)

                self.propagate_flow(tainted_origin, result_node)

                if func_name in self.ctx.function_returns:
                        return self.ctx.function_returns[func_name]
                return result_node
            
        if func_name in self.ctx.function_returns:
            return self.ctx.function_returns[func_name]

        return None

    # Visit attribute
    def visit_Attribute(self, node: ast.Attribute):
        name = self.resolve_name(node)
        if name and name in self.sources:
            source = Source(
                name=name,
                file=self.filename,
                lineNum=node.lineno,
                language="python",
                raw=node
            )
            tf = TaintFlow(
                source=source, 
                sink=None, 
                path=[source], 
                sanitized=False,
                endpoint=self.current_endpoint,
                http_methods=self.current_methods
            )
            self.taint_flows.append(tf)
            return source
        return self.tainted.get(name) or self.ctx.globals.get(name)
    
    def visit_BinOp(self, node: ast.BinOp):
        left_tainted = self.visit(node.left)
        right_tainted = self.visit(node.right)

        if not left_tainted and not right_tainted:
            return None

        op_node = Generic(
            name=self.resolve_name(node) or "BinOp",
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
    
    def visit_Module(self, node):
        self.generic_visit(node)

    def visit_ClassDef(self, node):
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        param_names = [arg.arg for arg in node.args.args]
        self.ctx.function_params[node.name] = param_names

        endpoint = None
        methods = []

        for decorator in node.decorator_list:
            # Matches: @something.route("/path")
            if (
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Attribute)
                and decorator.func.attr == "route"
                and decorator.args
                and isinstance(decorator.args[0], ast.Constant)
            ):
                endpoint = decorator.args[0].value  # e.g. "/test"

                # By default, we assume GET method
                methods = ["GET"]

                #Extract other methods if specified
                for kw in decorator.keywords:
                    if kw.arg == "methods" and isinstance(kw.value, ast.List):
                        methods = [elt.value for elt in kw.value.elts if isinstance(elt, ast.Constant)]

        previous_endpoint = self.current_endpoint  # save for now, set it back later
        previous_methods = getattr(self, 'current_methods', [])
        
        if endpoint:
            self.current_endpoint = endpoint
            self.current_methods = methods
            self.ctx.register_endpoint(node.name, endpoint)
        else:
            self.current_methods = []

        # Check each parameter as well
        for param in param_names:
            if param in self.ctx.globals:
                endpoints = self.ctx.param_endpoint.get(param, [])
                for j, tainted_origin in enumerate(self.ctx.globals[param]):
                    param_node = Source(
                        name=param,
                        file=self.filename,
                        lineNum=node.lineno,
                        language="python",
                        raw=node,
                    )
                    source = (
                        tainted_origin
                        if isinstance(tainted_origin, Source)
                        else Source(
                            name=tainted_origin.name,
                            file=tainted_origin.file,
                            lineNum=tainted_origin.lineNum,
                            language="python",
                            raw=tainted_origin.raw,
                        )
                    )

                    endpoint = (
                        self.ctx.endpoint_registry.get(node.name)
                        or (endpoints[j] if j < len(endpoints) else None)
                    )

                    tf = TaintFlow(
                        source=source,
                        sink=None,
                        path=[param_node],
                        sanitized=False,
                        endpoint=self.current_endpoint,
                        http_methods=self.current_methods
                    )
                    self.taint_flows.append(tf)
                    self.tainted[param] = param_node
 
        self.generic_visit(node)
        self.current_endpoint = previous_endpoint
        self.current_methods = previous_methods

    def visit_Expr(self, node: ast.Expr):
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
        name = self.resolve_name(node.value)

        if name and name in self.sources:
            param_name = None
            if isinstance(node.slice, ast.Constant):
                param_name = str(node.slice.value)
                self.ctx.add_endpoint_param(self.current_endpoint, param_name)

            source = Source(
                name=name,
                file=self.filename,
                lineNum=node.lineno,
                language="python",
                raw=node,
                param_name=param_name
            )

            tf = TaintFlow(
                source=source, 
                sink=None, 
                path=[source], 
                sanitized=False,
                endpoint=self.current_endpoint,
                http_methods=self.current_methods
            )
            self.taint_flows.append(tf)
            self.ctx.register_flow(tf)
            return source
        
        return self.visit(node.value)
    
    # Do imports as well
    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            if alias.asname:
                self.import_aliases[alias.asname] = alias.name

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = node.module or ""
        for alias in node.names:
            if alias.asname:
                canonical = f"{module}.{alias.name}" if module else alias.name
                self.import_aliases[alias.asname] = canonical

    def visit_If(self, node: ast.If):
        if isinstance(node.test, ast.Constant):
            if node.test.value is False:
                # If false, only visit orelse
                for child in node.orelse:
                    self.visit(child)
                return
            elif node.test.value is True:
                # If true, only visit the if and not the orelse
                for child in node.body:
                    self.visit(child)
                return

        # If value isn't constant, visit as usual
        self.generic_visit(node)


    def visit_List(self, node):
        elements_tainted = []
        for e in node.elts:
            taint_meta = self.visit(e)
            if taint_meta:
                elements_tainted.append(taint_meta)
    
        if not elements_tainted:
            return None
        
        list_node = Generic(
            name="List",
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node
        )

        for t in elements_tainted:
            self.propagate_flow(t, list_node)
        
        return list_node


    def visit_ListComp(self, node: ast.ListComp):
        generator_tainted = None

        for gen in node.generators:
            tainted_iter = self.visit(gen.iter)
            if tainted_iter:
                generator_tainted = tainted_iter
                break

        if not generator_tainted:
            return None

        comp_node = Generic(
            name="ListComp",
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node
        )
        
        self.propagate_flow(generator_tainted, comp_node)
        return comp_node
    

    def visit_Dict(self, node: ast.Dict):
        tainted_values = []

        for v in node.values:
            tainted_node = self.visit(v)
            if tainted_node:
                tainted_values.append(tainted_node)

        if not tainted_values: return None

        dict_node = Generic(
            name="Dict",
            file=self.filename,
            lineNum=node.lineno,
            language="python",
            raw=node
        )

        for t in tainted_values:
            self.propagate_flow(t, dict_node)

        return dict_node

       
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
                        sanitized=False,
                        endpoint=self.current_endpoint,
                        http_methods=self.current_methods
                    )
                    new_flows.append(new_tf)
        # Append all the new taint flows
        self.taint_flows.extend(new_flows)

    def resolve_name(self, node):
        if isinstance(node, ast.Name):
            return self.import_aliases.get(node.id, node.id)
        
        if isinstance(node, ast.Attribute):
            prefix = self.resolve_name(node.value)
            if prefix:
                if node.attr == "execute":
                    return "cursor.execute"
                return f"{prefix}.{node.attr}"

        # Subscripts
        if isinstance(node, ast.Subscript):
            return self.resolve_name(node.value)
        
        return None
    
    # Extract all target names from an assignment
    def extract_target_names(self, target) -> list[ast.AST]:
        if isinstance(target, (ast.Tuple, ast.List)):
            names = []
            for elt in target.elts:
                names.extend(self.extract_target_names(elt))
            return names
        return [target]

    # Return only flows that have reached a sink    
    def flows(self) -> list[TaintFlow]:
        ret = []
        #self.print_flows(self.taint_flows)
        for f in self.taint_flows:
            # if not complete move on
            if not f.is_complete():
                continue
            
            # Iterate through everything
            sanitized = False
            for node in f.path:
                if isinstance(node, Source):
                    # Not sanitized
                    sanitized = False
                if isinstance(node, Sanitizer) and f.sink.name in self.sanitizers[node.name]:
                    sanitized = True
            f.sanitized = sanitized

            ret.append(f)
        return ret


    # For debugging purposes
    def print_flows(self, flows: list[TaintFlow]):
        print(f"--- Printing {len(flows)} flows ---")
        for f in flows:
            if f.is_complete():
                print(f"Flow from {f.source.name} to {f.sink.name} at {f.sink.file}:{f.sink.lineNum}, sanitized: {f.sanitized}")
                print("  Path:")
                for node in f.path:
                    print(f"    {node.name} ({node.file}:{node.lineNum})")
            else:
                print(f"Incomplete flow from {f.source.name} with no sink, path length: {len(f.path)}")
                print("  Path:")
                for node in f.path:
                    print(f"    {node.name} ({node.file}:{node.lineNum})")
