from ..models.ast_model import TaintFlow,ASTNode

# Keep track of all flows across files.
class GlobalTaintContext:
    def __init__(self):
        # Need multiple in case they have the same name
        self.globals: dict[str, list[ASTNode]] = {}
        self.function_returns: dict[str, ASTNode] = {}
        self.function_params: dict[str, list[str]] = {}
        self.flows: list[TaintFlow] = []
        self.endpoint_registry: dict[str, str] = {}
        self.endpoint_params: dict[str, set[str]] = {}


    def add_global(self, name: str, node: ASTNode) -> bool:
        if name not in self.globals:
            self.globals[name] = []
        # Deduplicate by file and line
        for existing in self.globals[name]:
            if existing.file == node.file and existing.lineNum == node.lineNum:
                return False  # already exists
        self.globals[name].append(node)
        return True

    def register_endpoint(self, func_name: str, route: str):
        self.endpoint_registry[func_name] = route

    def add_endpoint_param(self, route:str, param: str):
        if route not in self.endpoint_params:
            self.endpoint_params[route] = set()
        self.endpoint_params[route].add(param)

    # For js, makes things easier
    def register_function_return(self, func_name: str, node: ASTNode):
        self.function_returns[func_name] = node

    def get_global(self, name: str) -> ASTNode | None:
        nodes = self.globals.get(name)
        return nodes[-1] if nodes else None
    
    def register_flow(self, tf: TaintFlow):
        self.flows.append(tf)