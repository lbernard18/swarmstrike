.PHONY: test clean

test:
	python -m pytest tests/test_parser_py.py -v

test-debug:
	python -m pytest tests/test_parser_py.py -v --print-ast -s

print-ast:
	@set PYTHONPATH=. && python -m tests.test_parser_py $(path)
	
clean:
	if exist .pytest_cache rmdir /s /q .pytest_cache
	for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"