# Yes, we need these as well.
PYTHON_SANITIZERS = {
    "html.escape"           : ["render_template_string", "print"],
    "markupsafe.escape"     : ["render_template_string", "print"],
    "bleach.clean"          : ["render_template_string", "print"],
    "shlex.quote"           : ["os.system", "subprocess.run", "subprocess.call", "subprocess.Popen"],
    "os.path.basename"      : ["open"],
}

JS_SANITIZERS = {
    "DOMPurify.sanitize"    : ["innerHTML", "outerHTML", "document.write", "res.send", "dangerouslySetInnerHTML"],
    "sanitizeHtml"          : ["innerHTML", "outerHTML", "document.write", "res.send", "dangerouslySetInnerHTML"],
    "he.escape"             : ["innerHTML", "outerHTML", "document.write", "res.send", "dangerouslySetInnerHTML"],
    "encodeURIComponent"    : ["innerHTML", "outerHTML", "document.write", "res.send"],
    "validator.escape"      : ["innerHTML", "outerHTML", "document.write", "res.send", "db.query", "connection.query"],
    "mysql.escape"          : ["db.query", "connection.query"],
    "mysql.escapeId"        : ["db.query", "connection.query"],
    "pg.escapeLiteral"      : ["db.query", "connection.query"],
    "shellescape"           : ["child_process.exec", "child_process.execSync", "child_process.spawn"],
    "path.basename"         : ["fs.readFile", "fs.writeFile"],
}