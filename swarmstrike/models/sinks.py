# List of sources for python + js (defaults, non user-defined)
# TODO: Implement user-custom sinks
PYTHON_SINKS: dict[str, str] = {
    # identifier            : vulnerability class (for report generation in the future)
    "os.system"             : "cmdi",
    "subprocess.run"        : "cmdi",
    "subprocess.call"       : "cmdi",
    "subprocess.Popen"      : "cmdi",
    "eval"                  : "rce",
    "exec"                  : "rce",
    "compile"               : "rce",
    "cursor.execute"        : "sqli", # TODO: type checking oon these sqli objects
    "connection.execute"    : "sqli",
    "open"                  : "path-traversal",
    "pickle.loads"          : "deserialization",
    "yaml.load"             : "deserialization",
    "render_template_string": "ssti",
    "print"                 : "info",
}

JS_SINKS: dict[str, str] = {
    # identifier                    : vulnerability class (for report generation in the future)
    "eval"                          : "rce",
    "Function"                      : "rce",
    "child_process.exec"            : "cmdi",
    "child_process.execSync"        : "cmdi",
    "child_process.spawn"           : "cmdi",
    "db.query"                      : "sqli",
    "connection.query"              : "sqli",
    "innerHTML"                     : "xss",
    "outerHTML"                     : "xss",
    "document.write"                : "xss",
    "res.send"                      : "xss",
    "dangerouslySetInnerHTML"       : "xss",
    "fs.readFile"                   : "path-traversal",
    "fs.writeFile"                  : "path-traversal",
}