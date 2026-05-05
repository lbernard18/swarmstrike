import pytest
import ast
import json
import sys
from pathlib import Path
from swarmstrike.static.py_visitor import PythonVisitor
from swarmstrike.static.globalctx import GlobalTaintContext

# Path configuration
BASE_DIR = Path(__file__).parent / "test-files" / "test1vulnfilepy"
VULN_PATH = BASE_DIR / "vuln.py"
JSON_PATH = BASE_DIR / "expectations.json"

def load_expectations():
    with open(JSON_PATH, "r") as f:
        return json.load(f)

@pytest.mark.parametrize("func_name, expected", load_expectations().items())
def test_visitor_logic(func_name, expected, print_ast):

    # We create a fresh instance for every test to avoid cross-contamination
    ctx = GlobalTaintContext()
    visitor = PythonVisitor(filename=VULN_PATH, ctx=ctx)
    
    # Parse the AST of vuln.py
    with open(VULN_PATH, "r") as f:
        tree = ast.parse(f.read())
    
    # Extract the function to test
    func_node = next((n for n in ast.walk(tree) 
                     if isinstance(n, ast.FunctionDef) and n.name == func_name), None)
    
    if not func_node:
        pytest.fail(f"Function '{func_name}' not found in vuln.py")

    # Visit
    visitor.visit(func_node)
    flows = visitor.flows()
    is_vulnerable = len(flows) > 0


    try:
        assert is_vulnerable == expected["vulnerable"]
    except Exception as e:
        print(f"Vulnerability status mismatch for {func_name}. Expected {expected['vulnerable']}, got {is_vulnerable}")
        if print_ast:
            print(ast.dump(func_node, indent=4))
        raise e
    
    if expected["vulnerable"]:
        actual_types = [f.sink.vuln_class for f in flows if f.sink]
        try:
            assert expected["types"] == actual_types
        except Exception as e:
            print(f"Incorrect vulnerability type for {func_name}. Expected '{expected['types']}', found {actual_types}")
            if print_ast:
                print(ast.dump(func_node, indent=4))
            raise e
        
def print_ast_for_file(filepath):
    with open(filepath, "r") as f:
        tree = ast.parse(f.read())
    print(ast.dump(tree, indent=4))

    visitor = PythonVisitor(filename=filepath, ctx=GlobalTaintContext())
    visitor.visit(tree)
    flows = visitor.flows()
    visitor.print_flows(flows)

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else VULN_PATH
    print(f"--- Printing AST for: {target} ---")
    print_ast_for_file(target)