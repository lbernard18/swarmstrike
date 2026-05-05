from pathlib import Path
from swarmstrike.static.python_parser import PythonParser
from swarmstrike.static.visitor import TaintVisitor
import ast

parser = PythonParser()
trees = parser.parseCode(Path("../test-python-files"))

for file_path, tree in trees.items():
    print("FILE:", file_path)
    print(ast.dump(tree, indent=4))
    taint_visitor = TaintVisitor(filename=file_path)
    taint_visitor.visit(tree)

    taint_visitor.report()
