"""Pure text helpers used to display formulas, rules and timestamps (no Tk)."""
from datetime import datetime, date, timedelta

from src.models.formulas import Truth


# Remove one pair of outer parentheses
def strip_outer_parens(text: str) -> str:
    """'(¬P(a))' -> '¬P(a)'. Only strips a pair that really wraps the whole text."""
    text = text.strip()
    while len(text) >= 2 and text[0] == "(" and text[-1] == ")":
        depth = 0
        wraps = True
        for index, char in enumerate(text):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0 and index < len(text) - 1:
                    wraps = False
                    break
        if not wraps:
            break
        text = text[1:-1].strip()
    return text


# Format a formula for display
def fmt_formula(formula) -> str:
    return strip_outer_parens(formula.to_string())


# Format a default rule for display
def fmt_default(rule) -> str:
    """Prerequisite : justification, justification / conclusion"""
    prerequisite = "" if isinstance(rule.prerequisite, Truth) else fmt_formula(rule.prerequisite)
    justifications = ", ".join(sorted(fmt_formula(j) for j in rule.justifications))
    conclusion = fmt_formula(rule.conclusion)
    head = f"{prerequisite} : {justifications}".rstrip() if prerequisite else f": {justifications}".rstrip()
    return f"{head} / {conclusion}"


# Choose singular or plural by count
def plural(count: int, singular: str, plural_form: str = None) -> str:
    plural_form = plural_form or singular + "s"
    return f"{count} {singular if count == 1 else plural_form}"


# Format a duration in seconds
def fmt_ms(seconds: float) -> str:
    ms = seconds * 1000
    if ms < 1:
        return "<1 ms"
    if ms < 1000:
        return f"{ms:.0f} ms"
    return f"{seconds:.2f} s"


def fmt_clock(moment: datetime) -> str:
    return moment.strftime("%H:%M")


# Format a time relative to now
def fmt_when(moment: datetime, now: datetime = None) -> str:
    """'10:42' today, 'Yesterday, 16:08', '24 Nov, 09:15' otherwise."""
    now = now or datetime.now()
    if moment.date() == now.date():
        return fmt_clock(moment)
    if moment.date() == (now.date() - timedelta(days=1)):
        return f"Yesterday, {fmt_clock(moment)}"
    return f"{moment.day} {moment.strftime('%b')}, {fmt_clock(moment)}"


def fmt_edited(moment: datetime, now: datetime = None) -> str:
    now = now or datetime.now()
    if moment.date() == now.date():
        return f"Edited today, {fmt_clock(moment)}"
    if moment.date() == (now.date() - timedelta(days=1)):
        return f"Edited yesterday, {fmt_clock(moment)}"
    return f"Edited {moment.day} {moment.strftime('%b')}, {fmt_clock(moment)}"


def fmt_long_date(moment: date) -> str:
    return f"{moment.day} {moment.strftime('%b %Y')}"


SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"


# Convert a number to subscript digits
def subscript(number: int) -> str:
    return "".join(SUBSCRIPTS[int(d)] for d in str(number))
