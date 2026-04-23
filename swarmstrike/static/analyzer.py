import ast
from pathlib import Path

from .python_parser import PythonParser
from .js_parser import JavaScriptParser
from ..models.ast_model import TaintFlow
from ..models.findings import Report, Severity
from .visitor import TaintVisitor


# For both javascript and python parsers, do everything
# Aggregate results after
class Analyzer:
    def __init__(self):
        self.report = Report()

    # Analyze all python/js files under directory
    def analyze(self, path):
        # Python first
        trees = PythonParser().parse_code(path)
        for file_path, tree in trees.items():
            print(file_path)
            visitor = TaintVisitor(filename=file_path)
            visitor.visit(tree)
            print(visitor.flows())
            self.report.add_flows(visitor.flows())

        trees = JavaScriptParser().parse_code(path)
        for file_path, tree in trees.items():
            # TODO: finish this.
            pass
            
        return self.report