# Todo: python parser
import ast
from pathlib import Path

class PythonParser:
    def __init__(self):
        self.trees = {}

    def parse_code(self, path: Path):
        for file_path in path.rglob("*.py"):
            try:
                if file_path.is_file():
                    code = file_path.read_text(encoding="utf-8")
                    tree = ast.parse(code)
                    self.trees[file_path] = tree
            except Exception as e:
                print(f"Failed to parse file {file_path}, got error : {e}")
                
        return self.trees

