"""Literal extraction for single-line, two-sided numeric intervals."""
from decimal import Decimal
import re

NUMBER = r"[-+]?(?:\d{1,10}(?:\.\d{1,8})?|\.\d{1,8})"
SEP = r"(?:\s*\|\s*|\s+)"
ROW = re.compile(
    r"(?P<name>[a-zA-Z][\w .()/+%-]{0,79}?)" + SEP
    + fr"(?P<value>{NUMBER})" + SEP
    + r"(?P<unit>[%a-zA-Zµμ][\w./^%µμ-]{0,19})" + SEP
    + fr"(?P<low>{NUMBER})\s*(?:-|–|—|to)\s*(?P<high>{NUMBER})", re.I
)


def read_lab(text):
    match = ROW.fullmatch(text.strip())
    if not match:
        return None
    data = {k: v.strip() for k,v in match.groupdict().items()}
    data["flags"] = []
    if Decimal(data["low"]) > Decimal(data["high"]):
        data["flags"].append("Reversed interval · check source")
    return data
