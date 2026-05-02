# Converts a AST into sources and sinks
from ..models.sources import JS_SOURCES
from ..models.sinks import JS_SINKS
from ..models.sanitizers import JS_SANITIZERS
from ..models.ast_model import TaintFlow, Source, Sink, Generic, ASTNode, Sanitizer
from pathlib import Path
from .globalctx import GlobalTaintContext 

class JavascriptVisitor():
    def __init__(self, filename: Path, ctx: GlobalTaintContext, sources = JS_SOURCES, sinks = JS_SINKS, sanitizers = JS_SANITIZERS):
        self.filename = filename
        self.ctx = ctx
        self.taint_flows: list[TaintFlow] = []
        self.tainted: dict[str, ASTNode] = {}
        self.import_aliases: dict[str, str] = {}  # local name -> canonical name
        self._current_function: str | None = None  # for visit_ReturnStatement
        self.sources = sources
        self.sinks = sinks
        self.sanitizers = sanitizers

        # Same as pyvisitor
        self.current_endpoint: str | None = None

    def get_route_helper(self, node):
        # Hardcode these, realistically only use get and post
        
        if node.type != 'CallExpression':
            # Just to make sure, i think we only pass callexpression anyways
            return None
        
        callee = node.callee
        if not (hasattr(callee, 'type') and callee.type == 'MemberExpression'):
            return None
        
        method = self.resolve_name(callee.property)
        if method not in {"get", "post", "put", "delete"}:
            # TODO: Do we need any more of these?
            return None

        # First arg must be a string literal path
        if not node.arguments or not hasattr(node.arguments[0], 'value'):
            return None
        route = node.arguments[0].value
        if not isinstance(route, str):
            return None

        # how are things being handled (arrow, fn expr, identifier)
        handler = node.arguments[-1]
        handler_name = self.resolve_name(handler)  # None if anonymous

        return route, handler_name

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
        local = self.tainted.get(node.name)
        if local:
            return local
        global_nodes = self.ctx.globals.get(node.name)
        if global_nodes:
            return global_nodes[-1]
        return None

    # ~ visit_Assign (see also visit_AssignmentExpression) -> 'var x = y' or 'let x = y'
    def visit_VariableDeclarator(self, node):
        # God, we need to do const {exec} = require ... fml
        if (node.init and hasattr(node.init, 'type') and
            node.init.type == 'CallExpression' and
            self.resolve_name(node.init.callee) == 'require' and
            node.init.arguments and
            hasattr(node.id, 'type') and node.id.type == 'ObjectPattern'):
            # Another ugly ass if statement
            # I think? this one is correct, but need to do more extensive testing
            # Mark as TODO for now

            module_name = node.init.arguments[0].value
            for prop in node.id.properties:
                local_name = self.resolve_name(prop.value)
                imported_name = self.resolve_name(prop.key)
                if local_name and imported_name:
                    self.import_aliases[local_name] = f"{module_name}.{imported_name}"
            return None

        # need to also do function shenanigans
        target_name = self.resolve_name(node.id)
        if target_name and node.init and hasattr(node.init, 'type') and \
        node.init.type in ('FunctionExpression', 'ArrowFunctionExpression'):
            param_names = [self.resolve_name(p) for p in node.init.params if self.resolve_name(p)]
            self.ctx.function_params[target_name] = param_names

        tainted_node = self.visit(node.init)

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
        route_tuple = self.get_route_helper(node)
        if route_tuple:
            route, handler_name = route_tuple
            handler = node.arguments[-1]

            # Named function reference: app.get("/path", myHandler)
            if handler_name and handler_name in self.ctx.endpoint_registry:
                self.ctx.endpoint_registry[handler_name] = route

            # Inline handler: app.get("/path", (req, res) => { ... })
            elif hasattr(handler, 'type') and handler.type in ('FunctionExpression', 'ArrowFunctionExpression'):
                prev_endpoint = self.current_endpoint
                self.current_endpoint = route
                self.trivial_visit(handler)  # traverse the inline body
                self.current_endpoint = prev_endpoint
                return None  # already visited, don't continue

        func_name = self.resolve_name(node.callee)
        func_name_normalized = func_name # its a surprise tool that will help us later
        if func_name:
            # Normalize path-prefixed require aliases for ctx lookups
            parts = func_name.split('.')
            if parts[0].startswith('.') or '/' in parts[0]:
                func_name_normalized = parts[-1]

            if func_name in self.sources:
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
                self.ctx.register_flow(tf)
                return source

        for i, arg in enumerate(node.arguments):
            tainted_origin = self.visit(arg)
            if tainted_origin:
                result_node = None

                if func_name and func_name in self.sinks:
                    vuln = self.sinks[func_name]
                    result_node = Sink(
                        name=func_name,
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node,
                        vuln_class=vuln
                    )
                elif func_name in self.sanitizers:
                    result_node = Sanitizer(
                        name=func_name,
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node
                    )
                else:
                    result_node = Generic(
                        name=func_name or "AnonymousCall",
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node
                    )

                # Use normalized name so './utils.runCmd' matches ctx key 'runCmd'
                names = func_name_normalized or func_name
                if names and names in self.ctx.function_params:
                    param_names = self.ctx.function_params[names]
                    if i < len(param_names):
                        # Store result_node (current tail) not tainted_origin
                        self.ctx.add_global(param_names[i], result_node)

                self.propagate_flow(tainted_origin, result_node)

                if names and names in self.ctx.function_returns:
                    return self.ctx.function_returns[names]
                return result_node

        # Use normalized name so './utils.runCmd' matches ctx key 'runCmd'
        names = func_name_normalized or func_name
        if names and names in self.ctx.function_returns:
            return self.ctx.function_returns[names]

        return None

    # ~ visit_Attribute
    def visit_MemberExpression(self, node):
        attribute_name = self.resolve_name(node)

        if attribute_name and attribute_name in self.sources:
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
        
        # Check prefixes: "req.query.cmd" should match "req.query"
        if attribute_name:
            parts = attribute_name.split(".")
            for i in range(len(parts) - 1, 0, -1):
                prefix = ".".join(parts[:i])
                if prefix in self.sources:
                    source = Source(
                        name=prefix,
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node
                    )
                    tf = TaintFlow(source=source, sink=None, path=[source], sanitized=False)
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
    
    def visit_FunctionExpression(self, node):
        self.trivial_visit(node)
        return None

    def visit_ArrowFunctionExpression(self, node):
        self.trivial_visit(node)
        return None
    
    def visit_FunctionDeclaration(self, node):
        func_name = self.resolve_name(node.id)
        if func_name:
            param_names = [self.resolve_name(p) for p in node.params if self.resolve_name(p)]
            self.ctx.function_params[func_name] = param_names

            # Gotta do them parameters too
            for param in param_names:
                global_nodes = self.ctx.globals.get(param)
                if global_nodes:
                    origin = global_nodes[-1]
                    param_node = Generic(
                        name=param,
                        file=self.filename,
                        lineNum=self.get_line_nb(node),
                        language="javascript",
                        raw=node,
                    )
                    self.tainted[param] = param_node
                    source = (
                        origin if isinstance(origin, Source)
                        else Source(
                            name=origin.name,
                            file=origin.file,
                            lineNum=origin.lineNum,
                            language="javascript",
                            raw=origin.raw,
                        )
                    )
                    tf = TaintFlow(source=source, sink=None, path=[param_node], sanitized=False)
                    self.taint_flows.append(tf)

            prev = self._current_function
            self._current_function = func_name
            self.trivial_visit(node)
            self._current_function = prev
        else:
            self.trivial_visit(node)
        return None
    
    def visit_ReturnStatement(self, node):
        tainted_node = self.visit(node.argument) if node.argument else None
        if tainted_node and self._current_function:
            self.ctx.function_returns[self._current_function] = tainted_node
        return tainted_node

    def propagate_flow(self, from_tainted: ASTNode, to: ASTNode):
        new_flows = []
        for f in self.taint_flows:
            if f.path[-1] == from_tainted and (not isinstance(f.path[-1], Sink)):
                new_path = list(f.path)
                new_path.append(to)
                new_sink = to if isinstance(to, Sink) else f.sink\
            
                new_tf = TaintFlow(
                    source=f.source,
                    sink=new_sink,
                    path=new_path,
                    endpoint=self.current_endpoint
                )
                new_flows.append(new_tf)
        self.taint_flows.extend(new_flows)

    def resolve_name(self, node):
        if not hasattr(node, 'type'):
            return None

        if node.type == 'Identifier':
            return self.import_aliases.get(node.name, node.name)
        elif node.type == 'MemberExpression':
            obj_name = self.resolve_name(node.object)
            prop_name = self.resolve_name(node.property) if not node.computed else "*"
            return f"{obj_name}.{prop_name}" if obj_name else prop_name
        elif node.type == 'BinaryExpression':
            return node.operator
        return None
    
    def flows(self) -> list[TaintFlow]:
        ret = []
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