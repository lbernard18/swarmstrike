import cursor
import os
import shlex

def sanitizer(id):
    id = shlex.quote(id)
    os.system(id, shell=True)

def do_funny_stuff(id2):
    cursor.execute(id2)