
SQL_PAYLOADS: list[str] = [
    "3",
    "' AND (SELECT 1 FROM (SELECT(SLEEP(5)))a)--",
    "' OR 1=1 --"
]