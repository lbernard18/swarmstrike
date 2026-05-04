import pytest

def pytest_addoption(parser):
    parser.addoption(
        "--print-ast",
        action="store_true",
        default=False,
        help="Print the AST of the function node if a test assertion fails"
    )

@pytest.fixture
def print_ast(request):
    return request.config.getoption("--print-ast")
