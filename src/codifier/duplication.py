"""Detect exact repeated token blocks without executing source."""
import io
import json
import tokenize

from .baseline import finding_fingerprint

BLOCK_SIZE = 50
MAX_TOKENS = 100_000
IGNORED = {tokenize.ENCODING, tokenize.COMMENT, tokenize.NL,
           tokenize.NEWLINE, tokenize.ENDMARKER}


def detect_duplicates(sources):
    """Compare non-overlapping blocks of 50 significant tokens."""
    seen = {}
    findings = []
    token_count = 0
    for path, data in sources:
        try:
            tokens = [token for token in tokenize.tokenize(io.BytesIO(data).readline)
                      if token.type not in IGNORED]
        except (tokenize.TokenError, SyntaxError, UnicodeError):
            # Syntax diagnostics are handled by Ruff.
            continue
        token_count += len(tokens)
        if token_count > MAX_TOKENS:
            raise ValueError("Duplication analysis token limit exceeded.")
        for start in range(0, len(tokens) - BLOCK_SIZE + 1, BLOCK_SIZE):
            block = tokens[start:start + BLOCK_SIZE]
            key = tuple((token.type, token.string) for token in block)
            line, column = block[0].start
            if key in seen:
                original_path, original_line = seen[key]
                finding = {
                    "rule": "DUP001", "category": "maintainability",
                    "severity": "warning", "path": path,
                    "line": line, "column": column + 1,
                    "message": f"Repeated token block; first occurrence: {original_path}:{original_line}",
                    "suggested_action": "Review whether shared logic can be extracted.",
                    "analyser": "codifier",
                }
                finding["fingerprint"] = finding_fingerprint(
                    finding, json.dumps(key, separators=(",", ":")).encode("ascii")
                )
                findings.append(finding)
            else:
                seen[key] = (path, line)
    return findings
