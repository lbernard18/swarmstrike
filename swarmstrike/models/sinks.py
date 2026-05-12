from .ast_model import Severity

# List of sources for python + js (defaults, non user-defined)
# TODO: Implement user-custom sinks
PYTHON_SINKS: dict[str, tuple[str, Severity]] = {
    # identifier            : vulnerability class (for report generation in the future)
    "os.system"             : ("cmdi",          Severity.HIGH),
    "subprocess.run"        : ("cmdi",          Severity.HIGH),
    "subprocess.call"       : ("cmdi",          Severity.HIGH),
    "subprocess.Popen"      : ("cmdi",          Severity.HIGH),
    "eval"                  : ("rce",           Severity.CRITICAL),
    "exec"                  : ("rce",           Severity.CRITICAL),
    "compile"               : ("rce",           Severity.CRITICAL),
    "cursor.execute"        : ("sqli",          Severity.HIGH),
    "connection.execute"    : ("sqli",          Severity.HIGH),
    "open"                  : ("path-traversal",Severity.MEDIUM),
    "pickle.loads"          : ("deserialization",Severity.CRITICAL),
    "yaml.load"             : ("deserialization",Severity.MEDIUM),
    "render_template_string": ("ssti",          Severity.HIGH),
    "print"                 : ("info",          Severity.INFO),
}

JS_SINKS: dict[str, tuple[str, Severity]] = {
    # identifier                    : vulnerability class (for report generation in the future)
    "eval"                          : ("rce",           Severity.CRITICAL),
    "Function"                      : ("rce",           Severity.CRITICAL),
    "child_process.exec"            : ("cmdi",          Severity.HIGH),
    "child_process.execSync"        : ("cmdi",          Severity.HIGH),
    "child_process.spawn"           : ("cmdi",          Severity.HIGH),
    "db.query"                      : ("sqli",          Severity.HIGH),
    "connection.query"              : ("sqli",          Severity.HIGH),
    "innerHTML"                     : ("xss",           Severity.MEDIUM),
    "outerHTML"                     : ("xss",           Severity.MEDIUM),
    "document.write"                : ("xss",           Severity.MEDIUM),
    "res.send"                      : ("xss",           Severity.LOW),
    "dangerouslySetInnerHTML"       : ("xss",           Severity.MEDIUM),
    "fs.readFile"                   : ("path-traversal",Severity.MEDIUM),
    "fs.writeFile"                  : ("path-traversal",Severity.HIGH),
}