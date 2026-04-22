from pathlib import Path
from swarmstrike.static.js_parser import JavaScriptParser
import json

parser = JavaScriptParser()
# Run it in main swarmstrike directory
trees = parser.parse_code(Path("./tests/javascript-test-files"))

for file_path, tree in trees.items():
    print("FILE:", file_path)

    tree_dict = tree.toDict()

    print(json.dumps(tree_dict, indent=4, default=str))