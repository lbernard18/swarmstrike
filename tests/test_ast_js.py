from pathlib import Path
from swarmstrike.static.js_parser import JavaScriptParser
from swarmstrike.static.js_visitor import JSTaintVisitor
import json

parser = JavaScriptParser()
# Run it in main swarmstrike directory
trees = parser.parse_code(Path("./tests/surfclub_webapp"))

for file_path, tree in trees.items():
    taint_visitor = JSTaintVisitor(filename=file_path)
    taint_visitor.visit(tree)
    taint_visitor.report()