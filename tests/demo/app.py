from flask import Flask, request
import cursor

from tests.demo.utils import do_funny_stuff, sanitizer

app = Flask(__name__)

def yomama(danger):
    print("yomama")

@app.route("/sqli/cursor")
def sqli_cursor():
    uid1 = request.args      # source
    cursor.execute(uid1)     # sink: sqli

@app.route("/multi/file")
def multi_file():
    user_id = request.args
    do_funny_stuff(user_id)

@app.route("/sanitized")
def multi_file():
    user_id = request.args
    sanitizer(user_id)

@app.route("/yomama")
def multi_file():
    user_id = request.args
    yomama(user_id)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
