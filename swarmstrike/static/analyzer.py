<<<<<<< HEAD
from .python_parser import PythonParser
from .js_parser import JavaScriptParser
from ..models.findings import Report
from .py_visitor import PythonVisitor
from .js_visitor import JavascriptVisitor
from .globalctx import GlobalTaintContext
=======
import ast
from pathlib import Path

from .python_parser import PythonParser
from .js_parser import JavaScriptParser
from ..models.ast_model import TaintFlow
from ..models.findings import Report, Severity
<<<<<<< HEAD
from .visitor import TaintVisitor

>>>>>>> dd0579e (reporting stage 1)
=======
from .visitors import PythonVisitor, JavascriptVisitor
from .globalctx import GlobalTaintContext
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)

# For both javascript and python parsers, do everything
# Aggregate results after
class Analyzer:
<<<<<<< HEAD
    def __init__(self, effective_config):
        self.report = Report()
        self.pyctx = GlobalTaintContext()
        self.jsctx = GlobalTaintContext()
        self.visitors = {}
        self.config = effective_config
=======
    def __init__(self):
        self.report = Report()
<<<<<<< HEAD
>>>>>>> dd0579e (reporting stage 1)
=======
        self.pyctx = GlobalTaintContext()
        self.jsctx = GlobalTaintContext()
        self.visitors = {}
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)

    # Analyze all python/js files under directory
    def analyze(self, path):
        # Python first
<<<<<<< HEAD
        py_trees = PythonParser().parse_code(path)

        # Need to do two-pass sadly, otherwise it wont work
        # Learned this trick in cse 401 :)
        # Pass 1: register all function definitions across files
        for file_path, tree in py_trees.items():
            visitor = PythonVisitor(filename=file_path, ctx=self.pyctx, 
                                        sources=self.config["sources"]["python"],
                                        sinks=self.config["sinks"]["python"],
                                        sanitizers=self.config["sanitizers"]["python"])
            visitor.visit(tree)

        # Pass 2: re-visit with full global context populated
        for file_path, tree in py_trees.items():
            visitor = PythonVisitor(filename=file_path, ctx=self.pyctx, 
                                        sources=self.config["sources"]["python"],
                                        sinks=self.config["sinks"]["python"],
                                        sanitizers=self.config["sanitizers"]["python"])
            visitor.visit(tree)
            self.report.add_flows(visitor.flows())

        # Electric boogaloo
        js_trees = JavaScriptParser().parse_code(path)
        for file_path, tree in js_trees.items():
            visitor = JavascriptVisitor(filename=file_path, ctx=self.jsctx, 
                                        sources=self.config["sources"]["javascript"],
                                        sinks=self.config["sinks"]["javascript"],
                                        sanitizers=self.config["sanitizers"]["javascript"])
            visitor.visit(tree)

        for file_path, tree in js_trees.items():
            visitor = JavascriptVisitor(filename=file_path, ctx=self.jsctx, 
                                        sources=self.config["sources"]["javascript"],
                                        sinks=self.config["sinks"]["javascript"],
                                        sanitizers=self.config["sanitizers"]["javascript"])
            visitor.visit(tree)
            self.report.add_flows(visitor.flows())

=======
        trees = PythonParser().parse_code(path)

        # Need to do two-pass sadly, otherwise it wont work
        # Learned this trick in cse 401 :)
        # Pass 1: register all function definitions across files
        for file_path, tree in trees.items():
            visitor = PythonVisitor(filename=file_path, ctx=self.pyctx)
            visitor.visit(tree)
            self.visitors[file_path] = visitor

        # Pass 2: re-visit with full global context populated
        for file_path, tree in trees.items():
            visitor = PythonVisitor(filename=file_path, ctx=self.pyctx)
            visitor.visit(tree)
            self.report.add_flows(visitor.flows())

        # trees = JavaScriptParser().parse_code(path)
        # for file_path, tree in trees.items():
        #     visitor = JavascriptVisitor(filename=file_path, ctx=self.jsctx)
        #     visitor.visit(tree)
        #     print(visitor.flows())
        #     self.report.add_flows(visitor.flows())
            
>>>>>>> dd0579e (reporting stage 1)
        return self.report