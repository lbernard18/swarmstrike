# Converts a JavaScript esprima AST into sources and sinks
# See comments (starting with ~) for similarities with the Python visitor for visiting methods
from pathlib import Path
from ..models.sources import JS_SOURCES
from ..models.sinks import JS_SINKS
from ..models.ast_model import TaintFlow, Source, Sink, Generic, ASTNode

class JSTaintVisitor:
    def __init__(self, filename: Path):
        self.filename = filename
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

    def visit(self, node):
        if node is None:
            return None

        if isinstance(node, list):
            for item in node:
                self.visit(item)
            return None

        if not hasattr(node, 'type'):
            return None # Not esprima !!!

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
        return self.tainted.get(node.name)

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
            self.propagate_flow(tainted_node, target_node)
        else:
            self.tainted.pop(target_name, None)

        return None

    # ~ visit_Call
    def visit_CallExpression(self, node):
        func_name = self.resolve_name(node.callee)
        if func_name:
            print(f"Scanning function '{func_name}'")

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
                return source

        for arg in node.arguments:
            arg_name = self.resolve_name(arg)
            if arg_name:
                print(f"Argument : {arg_name}")

            tainted_origin = self.visit(arg)
            if tainted_origin:
                print("Tainted")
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
                self.propagate_flow(tainted_origin, result_node)
                return result_node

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