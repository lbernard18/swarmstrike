from flask import Flask, request
import cursor

from utils import do_funny_stuff, sanitizer

app = Flask(__name__)

@app.route("/sqli/cursor")
def sqli_cursor():
    uid1 = request.args      # source
    cursor.execute(uid1)     # sink: sqli

@app.route("/multi/file")
def multi_file():
    uid2 = request.args
    do_funny_stuff(uid2)

@app.route("/sanitized")
def multi_file():
    uid3 = request.args
    sanitizer(uid3)
