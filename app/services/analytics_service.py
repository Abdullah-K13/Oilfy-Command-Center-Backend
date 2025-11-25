import re

_identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_\.]*$")

def safe_identifier(name: str) -> str:
    if not _identifier.match(name):
        raise ValueError("Invalid identifier")
    return name
