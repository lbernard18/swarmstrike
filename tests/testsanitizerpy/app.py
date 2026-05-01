def satan(param):
    print("sanitized")

def yomama(param):
    print("bad")


def asdf():
    a1 = input()
    a2 = request.headers
    a3 = request.data

    t1 = satan(a1)
    t2 = satan(a2)
    t3 = satan(a3)

    yomama(t1)
    yomama(t2)
    yomama(t3)