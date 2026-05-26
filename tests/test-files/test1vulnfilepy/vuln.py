# A shit ton of vulnerable code
from flask import Flask, request, render_template_string
import os
import subprocess
import pickle
import yaml
import cursor
import sqlite3

app = Flask(__name__)
db_conn = sqlite3.connect(":memory:")

@app.route("/cmdi/direct")
def cmdi_direct():
    cmd = request.args          # source
    os.system(cmd)              # sink: cmdi

def cmdi_direct():
    cmd = request.args          # source
    aaa = cmd + "asdf"
    os.system(aaa)              # sink: cmdi


@app.route("/cmdi/subprocess")
def cmdi_subprocess():
    user_cmd = request.form     # source
    subprocess.run(user_cmd)    # sink: cmdi


@app.route("/cmdi/popen")
def cmdi_popen():
    raw = request.data          # source
    cleaned = raw               # hop: taint propagates through assignment
    subprocess.Popen(cleaned)   # sink: cmdi


@app.route("/cmdi/call")
def cmdi_call():
    header = request.headers    # source
    subprocess.call(header)     # sink: cmdi


@app.route("/rce/eval")
def rce_eval():
    expr = request.args         # source
    eval(expr)                  # sink: rce


@app.route("/rce/exec")
def rce_exec():
    body = request.json         # source
    code = body                 # hop
    exec(code)                  # sink: rce


@app.route("/rce/compile")
def rce_compile():
    form_data = request.form    # source
    step1 = form_data           # hop 1
    step2 = step1               # hop 2
    compile(step2)              # sink: rce


@app.route("/sqli/cursor")
def sqli_cursor():
    user_id = request.args      # source
    cursor.execute(user_id)     # sink: sqli


@app.route("/sqli/connection")
def sqli_connection():
    username = request.form     # source
    query = username            # hop: taint carried into query variable
    connection.execute(query)   # sink: sqli


@app.route("/ssti")
def ssti():
    template = request.args         # source
    render_template_string(template) # sink: ssti


@app.route("/path/read")
def path_read():
    filename = request.args     # source
    open(filename)              # sink: path-traversal


@app.route("/deser/pickle", methods=["POST"])
def deser_pickle():
    blob = request.data         # source
    pickle.loads(blob)          # sink: deserialization


# Ok, some more complicated stuff
@app.route("/path/read_hop")
def path_read_hop():
    cookie_val = request.cookies    # source
    path = cookie_val
    open(path)                      # sink: path-traversal

@app.route("/deser/yaml", methods=["POST"])
def deser_yaml():
    raw = request.data          # source
    payload = raw
    yaml.load(payload)          # sink: deserialization


@app.route("/multihop/three")
def multihop_three():
    source = request.args       # source
    a = source
    b = a
    c = b
    eval(c)                     # sink: rce


@app.route("/multihop/through_call")
def multihop_through_call():
    # Taint passes through an unknown (non-sanitizer) function before hitting a sink.
    raw = request.form          # source
    processed = transform(raw)
    os.system(processed)        # sink: cmdi

# Now do some safe stuff
@app.route("/safe/literal")
def safe_literal():
    os.system("ls -la")


@app.route("/safe/overwrite")
def safe_overwrite():
    user_input = request.args   # source - tainted
    user_input = "safe string"  # overwrite - untainted
    eval(user_input)            # should NOT be flagged


@app.route("/safe/unrelated")
def safe_unrelated():
    tainted = request.args      # source - tainted, never reaches a sink
    tainted = "SELECT 1"          # not tainted
    cursor.execute(tainted)       # should NOT be flagged

@app.route("/unreachable/vuln")
def unreachable_vuln():
    user_input = request.args   
    if False:
        eval(user_input)

@app.route("/unreachable/else")
def unreachable_else():
    user_input = request.args   
    if True:
        print("A")
    else:
        eval(user_input)

@app.route("/reachable/else")
def reachable_else():
    user_input = request.args   
    if False:
        print("A")
    else:
        eval(user_input)

@app.route("/complex/list_comprehension")
def complex_list_comp():
    tainted_list = [request.args.get("cmd")]
    processed = [item for item in tainted_list]
    os.system(processed[0])

@app.route("/complex/dict_propagation")
def complex_dict():
    data = {"key": request.headers.get("User-Agent")}
    payload = data["key"]
    os.system(payload)

@app.route("/complex/f_string")
def complex_f_string():
    user_input = request.args.get("name")
    query = f"SELECT * FROM users WHERE name = '{user_input}'"
    db_conn.execute(query)

@app.route("/complex/tuple_unpacking")
def complex_unpacking():
    tainted, safe = request.args.get("x"), "safe"
    os.system(tainted)

def helper_function(param):
    return param

@app.route("/complex/interprocedural")
def complex_interprocedural():
    user_data = request.form.get("data")
    result = helper_function(user_data)
    eval(result)


@app.route("/safe/cast_int")
def safe_cast_int():
    user_id = request.args.get("id")
    clean_id = int(user_id)
    db_conn.execute(f"SELECT * FROM products WHERE id = {clean_id}")

@app.route("/safe/boolean_check")
def safe_boolean():
    user_input = request.args.get("choice")
    if user_input == "delete":
        os.system("echo 'Deleting...'")

@app.route("/safe/partial_overwrite")
def safe_partial_overwrite():
    tainted = request.args.get("x")
    a, tainted = tainted, "fixed_string"
    os.system(tainted)


@app.route("/flow/while_loop")
def flow_while():
    user_input = request.args.get("data")
    x = 0
    while x < 1:
        os.system(user_input)
        x += 1

@app.route("/flow/try_except")
def flow_try_except():
    user_input = request.form.get("code")
    try:
        raise ValueError
    except ValueError:
        exec(user_input)