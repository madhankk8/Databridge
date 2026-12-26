import re

# Defense in depth for user text, model messages and local tool outputs.
SENSITIVE = re.compile(r"""(?ix)
    (?:password|passwd|pwd|secret|api[ _-]?key|token|authorization|credential|private[ _-]?key)
    ["']?\s*(?:[:=]|\bis\b(?!\s+(?:expired|missing|invalid|revoked|required)\b))\s*["']?[^\s"']
    |\b(?:bearer|basic(?!\s+authentication\b))\s+[\w.+/=-]{8,}
    |-----BEGIN\s+.*PRIVATE
    |\b(?:sk-|gh[pousr]_|github_pat_|AKIA|xox[baprs]-)[\w-]{6,}
    |eyJ[\w-]+\.[\w-]+\.[\w-]+
    |[\w.+-]+@[\w.-]+\.\w+
    |(?:https?|snowflake)://(?!example\.com\b)
    |[\w.-]+\.snowflakecomputing\.com
    |\b(?:\d{1,3}\.){3}\d{1,3}\b
    |\b[a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12}\b
    |[a-z0-9_+/=-]{40,}
""")


def check(text):
    if SENSITIVE.search(text):
        raise ValueError("Sensitive content blocked")
    return text
