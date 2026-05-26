
SQL_PAYLOADS: list[str] = [
    "' AND (SELECT 1 FROM (SELECT(SLEEP(5)))a)--",
    "' OR 1=1 --",
    "1' OR '1'='1",
    "2"
]