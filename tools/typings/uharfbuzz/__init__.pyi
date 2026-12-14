# uharfbuzz is a compiled extension without type information: its attributes are untyped.
from typing import Any

def __getattr__(name: str) -> Any: ...
