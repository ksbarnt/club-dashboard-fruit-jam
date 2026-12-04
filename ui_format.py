# SPDX-License-Identifier: MIT
"""Cell-text formatting shared by more than one dashboard view."""

# Short forms of V5RC elimination results, to fit narrow Finals columns.
_FINALS_ABBREV = {
    "Round of 16": "R16",
    "Quarterfinalist": "QF",
    "Semifinalist": "SF",
    "Finalist": "Finalist",
    "Champion": "Champ",
    "Tournament Champion": "Champ",
}


def format_finals(finals):
    """A team's Finals cell: VIQRC's finals rank as-is, V5RC's elimination
    result abbreviated (e.g. "QF"), or "--" when there's no result yet."""
    if finals is None:
        return "--"
    return _FINALS_ABBREV.get(finals, str(finals))
