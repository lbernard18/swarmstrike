# List of sinks for python + js (defaults, non-user defined)
# TODO: Implement user-custom sources
PYTHON_SOURCES: dict[str, str] = {
    # identifier            : source label (for report generation in the future)
    "request.args"          : "Flask/Django query params",
    "request.form"          : "Flask/Django form body",
    "request.json"          : "Flask/Django JSON body",
    "request.data"          : "Flask/Django raw body",
    "request.cookies"       : "Flask/Django cookies",
    "request.headers"       : "Flask/Django headers",
    "request.args.get"      : "Flask/Django query params",
    "request.form.get"      : "Flask/Django form body",
    "request.json.get"      : "Flask/Django JSON body",
    "request.data.get"      : "Flask/Django raw body",
    "request.cookies.get"   : "Flask/Django cookies",
    "request.headers.get"   : "Flask/Django headers",
    # Not sure if these actually are needed but good to make note of
    # environment vars/input/argv could also be sources but assume those are secured by the developer?
    # "open"                  : "file read",
    "input"          : "Standard input",
}

JS_SOURCES: dict[str, str] = {
    # identifier            : source label (for report generation in the future)
    "req.body"              : "Express request body",
    "req.query"             : "Express query params",
    "req.params"            : "Express route params",
    "req.headers"           : "Express request headers",
    "req.cookies"           : "Express cookies",
    "process.env"           : "environment variables",
    "location.search"       : "browser URL query string",
    "location.hash"         : "browser URL hash",
    "document.cookie"       : "browser cookies",
}
