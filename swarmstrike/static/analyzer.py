import ast
from pathlib import Path

from .python_parser import PythonParser
from .js_parser import JavaScriptParser
from ..models.ast_model import TaintFlow
from ..models.findings import Report, Severity
from .py_visitor import PythonVisitor
from .js_visitor import JavascriptVisitor
from .globalctx import GlobalTaintContext

# For both javascript and python parsers, do everything
# Aggregate results after
class Analyzer:
    def __init__(self):
        self.report = Report()
        self.pyctx = GlobalTaintContext()
        self.jsctx = GlobalTaintContext()
        self.visitors = {}

    # Analyze all python/js files under directory
    def analyze(self, path):
        # Python first
        py_trees = PythonParser().parse_code(path)

        # Need to do two-pass sadly, otherwise it wont work
        # Learned this trick in cse 401 :)
        # Pass 1: register all function definitions across files
        for file_path, tree in py_trees.items():
            visitor = PythonVisitor(filename=file_path, ctx=self.pyctx)
            visitor.visit(tree)
            self.visitors[file_path] = visitor

        # Pass 2: re-visit with full global context populated
        for file_path, tree in py_trees.items():
            visitor = self.visitors[file_path]
            visitor.visit(tree)
            self.report.add_flows(visitor.flows())

        js_trees = JavaScriptParser().parse_code(path)
        js_visitors = {}

        for file_path, tree in js_trees.items():
            visitor = JavascriptVisitor(filename=file_path, ctx=self.jsctx)
            visitor.visit(tree)
            js_visitors[file_path] = visitor

        for file_path, tree in js_trees.items():
            visitor = js_visitors[file_path]
            visitor.visit(tree)
            self.report.add_flows(visitor.flows())

        return self.report