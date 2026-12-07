"""Small text helpers shared by the pipeline."""
import re

ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")


def clean(value):
    """Return value as a string with zero-width chars removed and spaces collapsed."""
    if not isinstance(value, str):
        return ""
    return " ".join(ZERO_WIDTH.sub("", value).split())
