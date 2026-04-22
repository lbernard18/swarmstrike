from pathlib import Path
from swarmstrike.static.python_parser import PythonParser
import ast

parser = PythonParser()
trees = parser.parseCode(Path("../test-python-files"))

for file_path, tree in trees.items():
    print("FILE:", file_path)
    print(ast.dump(tree, indent=4))

