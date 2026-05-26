from .sql_payloads import SQL_PAYLOADS
from .timeout_payloads import TIMEOUT_PAYLOADS

PAYLOAD_MAP = {
    "rce": TIMEOUT_PAYLOADS,
    "cmdi": TIMEOUT_PAYLOADS,
    "sqli": SQL_PAYLOADS,
}