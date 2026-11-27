"""Small helpers that write numbers the Indian way (lakh and crore)."""

import math

RS = "\u20b9"


def _is_missing(value):
    return value is None or (isinstance(value, float) and math.isnan(value))


def money(value):
    """Write a rupee amount using L Cr (lakh crore), Cr (crore) or L (lakh)."""
    if _is_missing(value):
        return "n/a"
    size = abs(value)
    if size >= 1e12:
        return f"{RS}{value / 1e12:,.2f} L Cr"
    if size >= 1e7:
        return f"{RS}{value / 1e7:,.1f} Cr"
    if size >= 1e5:
        return f"{RS}{value / 1e5:,.1f} L"
    return f"{RS}{value:,.0f}"


def count(value):
    """Write a plain count using Cr (crore) or L (lakh)."""
    if _is_missing(value):
        return "n/a"
    size = abs(value)
    if size >= 1e7:
        return f"{value / 1e7:,.1f} Cr"
    if size >= 1e5:
        return f"{value / 1e5:,.1f} L"
    return f"{value:,.0f}"


def rupee(value):
    """Write a small rupee value such as an average payment."""
    if _is_missing(value):
        return "n/a"
    return f"{RS}{value:,.0f}"


def ratio(value):
    """Write a ratio with one decimal."""
    if _is_missing(value):
        return "n/a"
    return f"{value:,.1f}"


def percent(value, signed=True):
    """Write a percentage, with a plus sign for growth if signed."""
    if _is_missing(value):
        return "n/a"
    return f"{value:+.1f}%" if signed else f"{value:.1f}%"


def share(value):
    """Write a share of a total, for example 23.7%."""
    return percent(value, signed=False)


FORMATTERS = {"money": money, "count": count, "rupee": rupee, "ratio": ratio, "share": share}


def by_kind(kind, value):
    """Pick the right writer for a metric kind."""
    return FORMATTERS[kind](value)
