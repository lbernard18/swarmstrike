from flask import request
import os
from flow import run_cmd

app = Flask(__name__)

@app.route("/cmdi/indirect")
def cmdi_indirect():
    cmd = request.args   # source
    run_cmd(cmd)  

@app.route("/cmdi/indirect2")
def cmdi_indirect2():
    cmd1 = request.args   # source
    run_cmd(cmd1)  