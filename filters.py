"""
Filters for printing TeX and Markdown to jinja templates.
See http://flask.pocoo.org/snippets/55/ for more info.
"""

import re

LATEX_SUBS = (
    (re.compile(r'\\'), r'\\textbackslash'),
    (re.compile(r'([#%&{}])'), r'\\\1'),
    (re.compile(r'~'), r'\~{}'),
    (re.compile(r'\^'), r'\^{}'),
    (re.compile(r'^"'), r"``"),
    (re.compile(r'"$'), r"''"),
    (re.compile(r'\.\.\.+'), r'\\ldots')
)


def escape_tex(value):
    """
    Escape TeX special characters
    """
    newval = value
    for pattern, replacement in LATEX_SUBS:
        newval = pattern.sub(replacement, newval, re.MULTILINE)
    return newval


def select_by_attr_name(array, attr, value):
    for d in array:
        if d[attr] == value:
            return d


def sort_by_attr(array, attr, reverse=False):
    if type(attr) is list:
        sorted_array = sorted(array, key=lambda x: tuple(str(x[a]) for a in attr), reverse=reverse)
    else:
        sorted_array = sorted(array, key=lambda x: str(x[attr]), reverse=reverse)
    return sorted_array


def sort_first_year(array, attr, reverse=False):
    return sorted(array, key=lambda x: int(re.findall(r'^\d{4}', str(x[attr]))[0]), reverse=reverse)

def sort_advisees(array, reverse=False):
    sort_order = {"Postdoctoral": 0, "Graduate": 1, "Graduate Committee": 2, "Independent Study": 3, "Undergraduate": 4}
    return sorted(array, key=lambda val: sort_order[val[0]], reverse=reverse)

def sort_universities(array, reverse=False):
    sort_order = {
        "University of Iowa": 0,
        "Dartmouth College": 1,
        "Boston University": 2,
        "Stony Brook University": 3
    }
    return sorted(array, key=lambda val: sort_order[val[0]], reverse=reverse)