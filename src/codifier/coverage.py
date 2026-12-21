"""Import existing coverage summaries without running project tests."""
import math
import xml.etree.ElementTree as ET

MAX_BYTES = 2_000_000


def read_coverage(path):
    if path is None:
        return {"status": "unavailable", "line_rate": None}
    if path.is_symlink():
        raise ValueError("Coverage input must be a regular file.")
    if not path.exists():
        raise ValueError(
            "Coverage XML file not found. Check the --coverage path or generate the XML first."
        )
    if not path.is_file():
        raise ValueError("Coverage input must be a regular file.")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Coverage report exceeds size limit.")
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("Coverage XML declarations are unsupported.")
    try:
        root = ET.fromstring(data.decode("utf-8-sig"))
        if root.tag != "coverage":
            raise ValueError("Expected a coverage XML report.")
        rate = float(root.attrib["line-rate"])
        if not math.isfinite(rate) or not 0 <= rate <= 1:
            raise ValueError("Invalid coverage line rate.")
    except (ET.ParseError, KeyError) as error:
        raise ValueError("Invalid coverage XML report.") from error
    return {"status": "available", "line_rate": rate}
