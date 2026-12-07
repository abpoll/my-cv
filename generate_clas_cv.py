"""
Build the CLAS Standard CV (.docx) from the same YAML and BibTeX data that
generate_cv.py uses for the LaTeX CV.

The CLAS template is opened as a style base (page setup, styles, header with
page number). Its body is cleared and the content is rebuilt with the same
styles, table widths, and fonts. Anything the data does not yet contain is
printed in yellow as [TODO ...] in the document and listed at the end of the
run, so a draft shows exactly which fields still need to be recorded.

Usage:  pixi run build-clas
"""

import datetime
import os
import re
import sys
from collections import Counter, OrderedDict
from xml.sax.saxutils import escape

import bibtexparser
import docx
import yaml
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

CONFIG_FILE = "_config.yml"
LOCAL_CONFIG_FILE = "_config.local.yml"
TEMPLATE = os.path.join("templates", "CLAS-Standard-CV-template.docx")
OUTPUT = os.path.join("docs", "Pollack-CLAS-CV.docx")
OWN_LAST = "Pollack"
OWN_IN_TEXT = "Pollack, A."

GAPS = OrderedDict()  # gap category -> list of details
COVERAGE = OrderedDict()  # CLAS template section -> number of entries printed


def cover(section, n):
    """Record how many entries a CLAS section received (0 = section omitted)."""
    COVERAGE[section] = COVERAGE.get(section, 0) + n


def gap(category, detail=""):
    GAPS.setdefault(category, [])
    if detail and detail not in GAPS[category]:
        GAPS[category].append(detail)


# ---------------------------------------------------------------- data loading


def read_yaml(path):
    with open(path, "r") as f:
        data = yaml.load(f, Loader=yaml.BaseLoader)
    return data


def clean(value):
    """Strip LaTeX escapes and braces from a data string."""
    if value is None:
        return ""
    s = str(value)
    s = s.replace("\\&", "&").replace("\\$", "$").replace("\\#", "#").replace("\\%", "%")
    s = s.replace("--", "–").replace("{", "").replace("}", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


class Data:
    def __init__(self):
        self.config = read_yaml(CONFIG_FILE)
        if os.path.exists(LOCAL_CONFIG_FILE):  # git-ignored private values, for example the phone number
            local = read_yaml(LOCAL_CONFIG_FILE) or {}
            self.config["person"].update(local.get("person", {}))
        self.person = self.config["person"]
        self.dir = self.config["paths"]["yaml_path"]
        self.bib_dir = self.config["paths"]["bib_path"]

    def yml(self, name, required=True):
        path = os.path.join(self.dir, name + ".yml")
        if not os.path.exists(path):
            if required:
                raise FileNotFoundError(path)
            return None
        return read_yaml(path)

    def bib(self, name):
        lib = bibtexparser.parse_file(os.path.join(self.bib_dir, name))
        return lib.entries


def bfield(entry, key):
    f = entry.fields_dict.get(key)
    return clean(f.value) if f is not None else ""


def byear(entry):
    """Year from `year`, falling back to `date` (biblatex style, e.g. 2026-01-20)."""
    return bfield(entry, "year") or bfield(entry, "date")[:4]


def bjournal(entry):
    return bfield(entry, "journal") or bfield(entry, "journaltitle")


def year_of(value):
    m = re.search(r"\d{4}", str(value))
    return int(m.group(0)) if m else 0


MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def month_num(value):
    v = str(value or "").strip().lower()[:3]
    return MONTHS.index(v) + 1 if v in MONTHS else 0


# --------------------------------------------------------------- name handling


def split_authors(raw):
    raw = re.sub(r"\s+", " ", str(raw or "")).strip()
    parts = re.split(r"\s+and\s+", raw)
    names = []
    for p in parts:
        p = re.sub(r"^and\s+", "", p.strip())
        p = p.rstrip(",").strip()
        if p and p.lower() != "others":
            names.append(p)
    return names


def initials(first):
    first = re.sub(r"\(.*?\)", "", first)
    out = []
    for tok in re.split(r"\s+", first.strip()):
        tok = tok.strip(".,")
        if not tok:
            continue
        out.append(tok[0].upper() + ".")
    return " ".join(out)


def format_author(name):
    """'Pollack, Adam B' -> ('Pollack', 'A. B.'); 'Jane Q. Doe' -> ('Doe', 'J. Q.')"""
    name = clean(name)
    if "," in name:
        last, first = [x.strip() for x in name.split(",", 1)]
    else:
        toks = name.split()
        last, first = toks[-1], " ".join(toks[:-1])
    return last, initials(first)


# Bib fields that list people Adam advised. All are underlined the same way (a single
# underline). Values are "Last, First" (or just "Last"), several joined by " and ".
# The three fields keep the kind of advisee in the data; give a field another style
# (for example "dotted" or "dash") to tell the groups apart in print.
ADVISEE_FIELDS = OrderedDict([
    ("advisedgrad", ("graduate student", "single")),
    ("advisedpostdoc", ("postdoc", "single")),
    ("advisedundergrad", ("undergraduate", "single")),
])
ADVISEE_LEGEND = "Underlined = student/postdoctoral advisee"


def advisee_lookup(entry):
    """[(surname lower, first initial or '', underline style)] for one bib entry."""
    out = []
    for field, (_, style) in ADVISEE_FIELDS.items():
        for name in split_authors(bfield(entry, field)):
            last, ini = format_author(name)
            out.append((last.lower(), ini[:1].upper(), style))
    return out


def advisee_style(last, ini, advisees):
    for a_last, a_ini, style in advisees or []:
        if a_last == last.lower() and (not a_ini or not ini or a_ini == ini[:1].upper()):
            return style
    return None


def author_segments(raw, advisees=None):
    segs = []
    names = split_authors(raw)
    for i, n in enumerate(names):
        last, ini = format_author(n)
        text = f"{last}, {ini}" if ini else last
        style = advisee_style(last, ini, advisees)
        segs += T(text, b=(last == OWN_LAST), u=style or False)
        if i < len(names) - 1:
            segs += T(", ")
    return segs


def last_first(name):
    """'Carter (Street) Roberts' -> 'Roberts, Carter (Street)'"""
    toks = clean(name).split()
    if len(toks) < 2:
        return clean(name)
    return f"{toks[-1]}, {' '.join(toks[:-1])}"


# ----------------------------------------------------------- rich text segments


class Seg:
    def __init__(self, text, b=False, i=False, u=False, link=None, hl=None, color=None):
        self.text, self.b, self.i, self.u = text, b, i, u
        self.link, self.hl, self.color = link, hl, color


def T(text, **kw):
    return [Seg(text, **kw)] if text != "" else []


def LINK(url, text=None):
    return [Seg(text or url, link=url, color="0000FF", u=True)]


def TODO(msg, category=None, detail=""):
    gap(category or msg, detail)
    return [Seg(f"[TODO: {msg}]", hl="yellow")]


class Builder:
    def __init__(self, template):
        self.doc = docx.Document(template)
        self.body = self.doc.element.body
        self.sectpr = self.body.find(qn("w:sectPr"))
        for child in list(self.body):
            if child is not self.sectpr:
                self.body.remove(child)

    # -- low level XML --------------------------------------------------------
    def _run(self, s, size=None):
        rpr = ""
        if s.b:
            rpr += "<w:b/><w:bCs/>"
        if s.i:
            rpr += "<w:i/><w:iCs/>"
        if s.color:
            rpr += f'<w:color w:val="{s.color}"/>'
        if size:
            rpr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        if s.hl:
            rpr += f'<w:highlight w:val="{s.hl}"/>'
        if s.u:
            rpr += f'<w:u w:val="{s.u if isinstance(s.u, str) else "single"}"/>'
        rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        run = f'<w:r>{rpr}<w:t xml:space="preserve">{escape(s.text)}</w:t></w:r>'
        if s.link:
            rid = self.doc.part.relate_to(s.link, RT.HYPERLINK, is_external=True)
            return f'<w:hyperlink r:id="{rid}" w:history="1">{run}</w:hyperlink>'
        return run

    def runs(self, segs, size=None):
        return "".join(self._run(s, size) for s in segs)

    def para_xml(self, segs=(), style=None, keep_next=False, left=None, hanging=None,
                 first_line=None, jc=None, size=None, border_bottom=False,
                 space_before=None, space_after=None, para_bold=False):
        ppr = ""
        if style:
            ppr += f'<w:pStyle w:val="{style}"/>'
        if keep_next:
            ppr += "<w:keepNext/>"
        if border_bottom:
            ppr += '<w:pBdr><w:bottom w:val="single" w:sz="12" w:space="1" w:color="auto"/></w:pBdr>'
        if space_before is not None or space_after is not None:
            sb = f' w:before="{space_before}"' if space_before is not None else ""
            sa = f' w:after="{space_after}"' if space_after is not None else ""
            ppr += f"<w:spacing{sb}{sa}/>"
        if left is not None or hanging is not None or first_line is not None:
            attrs = f' w:left="{left or 0}"'
            if hanging is not None:
                attrs += f' w:hanging="{hanging}"'
            if first_line is not None:
                attrs += f' w:firstLine="{first_line}"'
            ppr += f"<w:ind{attrs}/>"
        if jc:
            ppr += f'<w:jc w:val="{jc}"/>'
        if size or para_bold:
            mark = ""
            if para_bold:
                mark += "<w:b/><w:bCs/>"
            if size:
                mark += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
            ppr += f"<w:rPr>{mark}</w:rPr>"
        ppr = f"<w:pPr>{ppr}</w:pPr>" if ppr else ""
        return f"<w:p>{ppr}{self.runs(segs, size)}</w:p>"

    def add(self, xml):
        el = parse_xml(xml.replace("<w:p>", f"<w:p {nsdecls('w', 'r')}>", 1)
                       if xml.startswith("<w:p>") else
                       xml.replace("<w:tbl>", f"<w:tbl {nsdecls('w', 'r')}>", 1))
        self.sectpr.addprevious(el)

    # -- template-styled blocks ----------------------------------------------
    def spacer(self, size=12):
        self.add(self.para_xml([], size=size))

    def rule(self):
        self.add(self.para_xml([], size=4, border_bottom=True, keep_next=True))

    def header_rule(self):
        """Thick line between the name block and the contact table, built like Dannenberg's:
        a one-row, one-cell table with a heavy top border and a tiny empty paragraph."""
        sides = "".join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                        for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
        self.add(f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{sides}</w:tblBorders>'
                 '<w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" '
                 'w:noHBand="0" w:noVBand="0"/></w:tblPr><w:tblGrid><w:gridCol w:w="10800"/></w:tblGrid>'
                 '<w:tr><w:tc><w:tcPr><w:tcW w:w="10800" w:type="dxa"/><w:tcBorders>'
                 '<w:top w:val="single" w:sz="12" w:space="0" w:color="auto"/><w:left w:val="nil"/>'
                 '<w:bottom w:val="nil"/><w:right w:val="nil"/></w:tcBorders></w:tcPr>'
                 '<w:p><w:pPr><w:rPr><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr></w:pPr></w:p></w:tc></w:tr></w:tbl>')

    def heading(self, text):
        self.add(self.para_xml(T(text), style="heading", keep_next=True, left=0, size=26))

    depth = 2  # nesting level of the current heading; sets table indents (see entries)

    def section2(self, text):
        """Bold heading, indented 0.25in (as in Dannenberg's CV)."""
        self.depth = 2
        self.add(self.para_xml(T(text, b=True), style="section2", keep_next=True,
                               left=360, first_line=0, space_before=120, space_after=40))

    def section3(self, text):
        """Bold italic subheading indented 0.5in, with no underline (the template's section3 style underlines)."""
        self.depth = 3
        self.add(self.para_xml(T(text, b=True, i=True, u="none"), style="section3", keep_next=True,
                               left=720, space_before=80, space_after=80))

    def label(self, text):
        self.section3(text)

    def note(self, segs, left=360, size=20, space_before=None):
        self.add(self.para_xml(segs, style="section2", left=left, first_line=0, size=size,
                               space_before=space_before))

    def italic_line(self, text, left=900):
        """Small italic grouping line (for example an institution) above a table."""
        self.add(self.para_xml(T(text, i=True), style="section2", keep_next=True, left=left,
                               first_line=0, size=22, space_before=40, space_after=40))

    def table(self, widths, rows, indent=745, borders=False, header_row=False,
              cell_style=None, size=None, hanging=False, space_after=None):
        """rows: list of rows; row: list of cells; cell: list of paragraphs;
        paragraph: list of Seg (or ('center', [Seg]))."""
        total = sum(widths)
        b = ""
        if borders:
            sides = "".join(
                f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
            b = f"<w:tblBorders>{sides}</w:tblBorders>"
        tblpr = (f'<w:tblW w:w="{total}" w:type="dxa"/><w:tblInd w:w="{indent}" w:type="dxa"/>{b}'
                 '<w:tblLayout w:type="fixed"/>'
                 '<w:tblCellMar><w:left w:w="115" w:type="dxa"/><w:right w:w="115" w:type="dxa"/></w:tblCellMar>'
                 '<w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="0"/>')
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        out = [f"<w:tbl><w:tblPr>{tblpr}</w:tblPr><w:tblGrid>{grid}</w:tblGrid>"]
        for r_i, row in enumerate(rows):
            trpr = "<w:cantSplit/>"
            if header_row and r_i == 0:
                trpr += "<w:tblHeader/>"
            out.append(f"<w:tr><w:trPr>{trpr}</w:trPr>")
            for w, cell in zip(widths, row):
                tcb = ""
                if not borders:
                    tcb = ('<w:tcBorders><w:top w:val="nil"/><w:left w:val="nil"/>'
                           '<w:bottom w:val="nil"/><w:right w:val="nil"/></w:tcBorders>')
                out.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{tcb}</w:tcPr>')
                if not cell:
                    cell = [[]]
                for p_i, p in enumerate(cell):
                    jc = None
                    if isinstance(p, tuple):
                        jc, p = p
                    kw = dict(style=cell_style, size=size, jc=jc)
                    if space_after is not None and p_i == len(cell) - 1:
                        kw["space_after"] = space_after  # gap between rows, after a cell's last line
                    if cell_style in ("section2", "content1"):
                        kw["left"] = 0
                    if cell_style == "section2":
                        kw["first_line"] = 0
                    if hanging:
                        kw["left"], kw["hanging"] = 187, 187
                    out.append(self.para_xml(p, **kw))
                out.append("</w:tc>")
            out.append("</w:tr>")
        out.append("</w:tbl>")
        self.add("".join(out))
        self.spacer(8)

    def entries(self, rows, indent=None, date_width=1710):
        """Two-column 'date | details' table as in the CLAS template. Indented further
        under a subheading (section3), like Dannenberg's CV."""
        if not rows:
            return
        trows = []
        for date, details in rows:
            if details and not isinstance(details[0], list):
                details = [details]
            trows.append([[date], details])
        if indent is None:
            indent = 900 if self.depth >= 3 else 745
        details = 10800 - indent - date_width
        self.table([date_width, details], trows, indent=indent, cell_style="section2", size=22, space_after=60)

    def numbered(self, rows):
        """Publication-style table: number | entry. Numbers run from the oldest (1) to the
        newest (highest) but are printed newest first, so adding a paper never renumbers."""
        if not rows:
            return
        n = len(rows)
        trows = [[[T(f"{n - i}.")], [segs]] for i, segs in enumerate(rows)]
        self.table([641, 9644], trows, indent=727, cell_style=None, size=None, space_after=80)

    def plain(self, rows):
        """Publication-style list without numbers: one entry per row."""
        if not rows:
            return
        self.table([10285], [[[segs]] for segs in rows], indent=727, cell_style=None, size=None,
                   space_after=80)


# -------------------------------------------------------------------- sections


MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def mon_year(year, month=""):
    """'Aug 2021' if a month is recorded (number or name), else just the year."""
    year, month = clean(year), clean(month)
    if year.lower() == "present":
        return "Present"
    n = int(month) if month.isdigit() else month_num(month)
    return f"{MONTH_ABBR[n - 1]} {year}" if 1 <= n <= 12 else year


def years_range(start, end):
    s, e = clean(start), clean(end)
    if e.lower() == "present":
        e = "Present"
    if not e or s == e:
        return s
    return f"{s} - {e}"


def year_ranges(years):
    """[2019, 2020, 2021, 2023] -> '2019-2021, 2023'"""
    years = sorted(set(years))
    runs, start = [], None
    for y in years:
        if start is None:
            start = prev = y
        elif y == prev + 1:
            prev = y
        else:
            runs.append((start, prev))
            start = prev = y
    if start is not None:
        runs.append((start, prev))
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


def sort_key_recent(entry, start="start", end="end"):
    e = str(entry.get(end, ""))
    e_year = 9999 if e.lower() == "present" else year_of(e)
    return (e_year, year_of(entry.get(start, "")))


def header_block(b, data):
    p = data.person
    today = datetime.date.today()
    run_date = f"{today.strftime('%B')} {today.day}, {today.year}"
    b.add(b.para_xml(T(f"{p['first_name']} {p['last_name']}"), style="Subtitle"))
    b.add(b.para_xml(T(p["department"], b=True), style="Dates", para_bold=True))
    b.add(b.para_xml(T(f"Curriculum Vitae as of {run_date}"), style="Dates"))
    b.header_rule()
    addr = ", ".join(x for x in [p["address"].get("line1", ""), p["university"], p["address"].get("postcode", "")] if x)
    contact = [("Campus Address:", T(addr))]
    if p.get("phone"):
        contact.append(("Phone:", T(clean(p["phone"]))))
    contact += [("E-mail:", LINK("mailto:" + p["email"], p["email"])), ("Web:", LINK(p["web"], p["web"]))]
    rows = [[[("right", T(label, b=True))], [value]] for label, value in contact]
    b.table([2000, 8200], rows, indent=0, cell_style=None, size=22)
    b.rule()


def education_section(b, data):
    b.heading("Education and Professional History")
    # Higher education
    edu = data.yml("education")
    rows = []
    for univ, entry in edu.items():
        for deg in entry.get("degrees", []):
            rows.append((year_of(deg["year"]), deg["year"],
                         T(clean(deg["degree"]), b=True) + T(f", {clean(deg['subject'])}, {clean(univ)}")))
    rows.sort(key=lambda r: -r[0])
    b.section2("Higher Education")
    b.entries([(T(y), d) for _, y, d in rows])

    # Positions
    appts = data.yml("appointments")
    prow = []
    for univ, positions in appts.items():
        for pos in positions:
            det = T(clean(pos["role"]), b=True) + T(f", {clean(pos['org'])}, {clean(univ)}")
            prow.append((sort_key_recent(pos), T(years_range(pos["start"], pos["end"])), det))
    prow.sort(key=lambda r: r[0], reverse=True)
    b.section2("Professional and Academic Positions")
    b.entries([(d, x) for _, d, x in prow])

    cover("Higher Education", len(rows))
    cover("Professional and Academic Positions", len(prow))

    # Honors: awards with the same title and organization are merged into one
    # row with a year range; an optional `award` string prints in parentheses.
    awards = data.yml("awards")["awards"]
    merged = OrderedDict()
    for a in awards:
        merged.setdefault((clean(a["title"]), clean(a["org"]), clean(a.get("award", ""))), []).append(a)
    arows = []
    for (title, org, award), items in merged.items():
        years = sorted({year_of(a["year"]) for a in items})
        detail = T(title, b=True)
        if award:
            detail += T(" " + (award if award.startswith("(") else f"({award})"))
        arows.append((years[-1], T(year_ranges(years)), detail + T(f", {org}")))
    arows.sort(key=lambda r: -r[0])
    b.section2("Honors and Awards")
    b.entries([(d, x) for _, d, x in arows])
    cover("Honors and Awards", len(arows))

    # Memberships (omitted until data/memberships.yml has entries)
    mem = data.yml("memberships", required=False)
    if mem:
        mem = sorted(mem, key=lambda m: -year_of(m.get("start", "")))
        b.section2("Memberships")
        b.entries([(T(years_range(m.get("start", ""), m.get("end", "present"))), T(clean(m["name"]))) for m in mem])
    cover("Memberships", len(mem or []))
    b.rule()


SEMESTER_ORDER = {"Spring": 1, "Summer": 2, "Fall": 3, "Winter": 0}


def term_key(c):
    return (year_of(c.get("year", "")), SEMESTER_ORDER.get(c.get("semester", ""), 0))


def teaching_table(b, courses, require_enrollment):
    show_enr = require_enrollment or any(c.get("enrollment") for c in courses)
    groups = OrderedDict()
    for c in sorted(courses, key=term_key, reverse=True):
        groups.setdefault((c["title"], c.get("course", "")), []).append(c)
    head = [[T("Term", b=True)], [T("Course#", b=True)], [T("Title", b=True)]]
    if show_enr:
        head.append([("center", T("Final Enrollment", b=True))])
    rows = [head]
    for (title, course), items in groups.items():
        terms = [T(f"{c['semester']} {c['year']}") for c in items]
        enr = []
        for c in items:
            if c.get("enrollment"):
                enr.append(("center", T(clean(c["enrollment"]))))
            elif require_enrollment:
                enr.append(("center", TODO("enrollment", "teaching.yml: enrollment missing",
                                           f"{title} {c['semester']} {c['year']}")))
            else:
                enr.append(("center", []))
        title_segs = T(clean(title))  # role is not printed in this CV
        row = [terms, [T(clean(course))], [title_segs]]  # course code as recorded
        if show_enr:
            row.append(enr)
        rows.append(row)
    widths = [1728, 1500, 4800, 1530] if show_enr else [1728, 1500, 6330]
    b.table(widths, rows, indent=720, borders=True, header_row=True, cell_style=None, size=None)


def teaching_kind(c):
    """`kind` in teaching.yml: taught (default), ta (assistantship), or guest (guest teaching)."""
    k = clean(c.get("kind", "")).lower()
    return k if k in ("ta", "guest") else "taught"


# Dannenberg's CLAS CV lists only courses taught. Set to True to also print teaching
# assistantships and guest teaching (rows with kind: ta / guest in teaching.yml).
INCLUDE_TA_AND_GUEST_TEACHING = False


def teaching_groups(b, label, courses):
    by_univ = OrderedDict()
    for c in sorted(courses, key=term_key, reverse=True):
        by_univ.setdefault(c["university"], []).append(c)
    b.section3(label)
    for univ, items in by_univ.items():
        b.italic_line(clean(univ), left=900)
        teaching_table(b, items, False)


def teaching_section(b, data):
    classes = data.yml("teaching")["classes"]
    b.heading("Teaching")
    b.section2("Courses Taught at the University of Iowa")
    taught = [c for c in classes if teaching_kind(c) == "taught"]
    iowa = [c for c in taught if c["university"] == "University of Iowa"]
    teaching_table(b, iowa, True)
    cover("Courses Taught at the University of Iowa", len(iowa))
    others = [c for c in taught if c["university"] != "University of Iowa"]
    cover("Additional Courses Taught", len(others))
    if others:
        teaching_groups(b, "Additional Courses Taught", others)
    tas = [c for c in classes if teaching_kind(c) == "ta"]
    guest = [c for c in classes if teaching_kind(c) == "guest"]
    cover("Teaching Assistantships (not printed in CLAS CV)", len(tas))
    cover("Guest Teaching (not printed in CLAS CV)", len(guest))
    if INCLUDE_TA_AND_GUEST_TEACHING:
        if tas:
            teaching_groups(b, "Teaching Assistantships", tas)
        if guest:
            teaching_groups(b, "Guest Teaching", guest)
    mentoring_section(b, data)
    b.rule()


MENTOR_TYPES = ["Postdoctoral", "Graduate", "Undergraduate"]


def mentoring_row(a):
    """(sort key, years, [name line, role line]); the institution is the grouping line above."""
    role = clean(a.get("role", ""))
    if advising_kind(a) == "committee":
        role = clean(a.get("degree", ""))  # committee service: just the degree (Ph.D.), no "Member"
    elif a.get("degree"):
        role = f"{clean(a['degree'])} {role}".strip()
    if "capstone" in role.lower() or clean(a.get("project", "")).lower() == "true":
        who = clean(a["name"])
    else:
        who = last_first(a["name"])
    field = clean(a.get("field", ""))
    lines = [T(who) + (T(f", {field}") if field else [])]
    if role:
        lines.append(T(role))
    date = f"{mon_year(a['start'], a.get('start_month', ''))} - {mon_year(a['end'], a.get('end_month', ''))}"
    return sort_key_recent(a), T(date), lines


def advising_kind(a):
    """By `type`: Graduate Committee and Independent Study get their own sections;
    everything else (Postdoctoral, Graduate, Undergraduate) is advising."""
    t = clean(a.get("type", ""))
    return {"Graduate Committee": "committee", "Independent Study": "independent"}.get(t, "advising")


def mentoring_blocks(b, items, section_level=False):
    """Group by institution (italic line, most recent first), then one table per institution."""
    by_univ = OrderedDict()
    for a in sorted(items, key=sort_key_recent, reverse=True):
        by_univ.setdefault(clean(a["university"]), []).append(a)
    label_left, indent = (540, 720) if section_level else (900, 1080)
    for univ, group in by_univ.items():
        b.italic_line(univ, left=label_left)
        rows = sorted((mentoring_row(a) for a in group), key=lambda r: r[0], reverse=True)
        b.entries([(d, x) for _, d, x in rows], indent=indent, date_width=1400)


def mentoring_section(b, data):
    """Student Mentoring (advisees only, most senior first), then Graduate Committees and Independent Study."""
    adv = data.yml("advising")["advising"]
    advisees = [a for a in adv if advising_kind(a) == "advising"]
    cover("Student Mentoring (advisees)", len(advisees))
    b.section2("Student Mentoring")
    for t in MENTOR_TYPES:
        items = [a for a in advisees if clean(a.get("type", "")) == t]
        if items:
            b.section3(t)
            mentoring_blocks(b, items)
    for kind, label in (("committee", "Graduate Committee Membership"),
                        ("independent", "Independent Study Instruction")):
        items = [a for a in adv if advising_kind(a) == kind]
        cover(label, len(items))
        if items:
            b.section2(label)
            mentoring_blocks(b, items, section_level=True)


CONTRIB = {"lead": "*", "senior": "*", "secondary": "**", "equal": "***", "minor": "****"}


def marker(entry):
    """Contribution marker (first on the line). `lead` means you led the work."""
    c = bfield(entry, "contribution").lower()
    if c in CONTRIB:
        return T(CONTRIB[c] + " ")
    if c:
        return T(c + " ")
    return TODO("*", "bib: `contribution` missing (lead/senior/secondary/equal/minor)", entry.key) + T(" ")


def link_segs(entry):
    doi = bfield(entry, "doi")
    url = bfield(entry, "url")
    if doi:
        return T(" ") + LINK(f"https://doi.org/{doi}")
    if url:
        return T(" ") + LINK(url)
    return []


def end_sentence(text):
    text = text.strip()
    return text if text[-1:] in ".?!" else text + "."


def journal_entry(entry):
    segs = marker(entry) + author_segments(bfield(entry, "author"), advisee_lookup(entry))
    segs += T(f" ({byear(entry)}). " + end_sentence(bfield(entry, "title")) + " ")
    journal = bjournal(entry)
    vol, num, pages = bfield(entry, "volume"), bfield(entry, "number"), bfield(entry, "pages")
    if vol in ("0", ""):
        vol = num = ""
    if re.fullmatch(r"0+[–-]0+", pages or ""):
        pages = ""
    segs += T(journal, i=True)
    if vol:
        segs += T(f", {vol}" + (f"({num})" if num else ""))
    if pages:
        segs += T(f", {pages}")
    segs += T(".")
    return segs + link_segs(entry)


def simple_entry(entry, with_marker=True):
    """Preprints, manuscripts, reports, and comments all carry a contribution marker."""
    segs = marker(entry) if with_marker else []
    segs += author_segments(bfield(entry, "author"), advisee_lookup(entry))
    segs += T(f" ({byear(entry)}). " + end_sentence(bfield(entry, "title")))
    return segs + link_segs(entry)


def by_recent(entries):
    return sorted(entries, key=lambda e: (year_of(byear(e)), month_num(bfield(e, "month"))),
                  reverse=True)


def software_data_row(entry):
    """Code/data archive for a paper (its bib `repo` field), written like a citation:
    marker, authors (year). Code and data archive for: title. link. Uses the paper's contribution."""
    segs = marker(entry) + author_segments(bfield(entry, "author"), advisee_lookup(entry))
    segs += T(f" ({byear(entry)}). Code and data archive for: " + end_sentence(bfield(entry, "title")) + " ")
    return segs + LINK(bfield(entry, "repo"))


def repository_row(r):
    """A repository you made or maintain that is not tied to one publication (data/software.yml).
    Fields: title, type (Software or Data), url, description, published (year) or start/end,
    maintenance (for example active), annotation (for example usage counts), and an optional
    contribution (lead, senior, secondary, equal, minor) that prints a marker."""
    start, end = clean(r.get("start", "")), clean(r.get("end", ""))
    date = clean(r.get("published", "")) or (years_range(start, end) if end else start)
    c = clean(r.get("contribution", "")).lower()
    segs = T(CONTRIB.get(c, c) + " ") if c else []
    segs += T(clean(r["title"]) + (f" ({date})" if date else ""))
    segs += T(". " + end_sentence(clean(r["description"]))) if r.get("description") else T(".")
    if r.get("maintenance"):
        segs += T(f" Maintenance: {clean(r['maintenance']).capitalize()}.")
    if r.get("annotation"):
        segs += T(" " + end_sentence(clean(r["annotation"])))
    if r.get("url"):
        segs += T(" ") + LINK(clean(r["url"]))
    return (year_of(date), sort_key_recent(r)), segs


def software_data_section(b, data, papers):
    repos = by_recent([e for e in papers if bfield(e, "repo")])
    items = data.yml("software", required=False) or []
    groups = OrderedDict()
    for r in items:
        kind = clean(r.get("type", "")).title() or "Software"
        groups.setdefault({"Dataset": "Data", "Datasets": "Data"}.get(kind, kind), []).append(r)
    cover("Software and Data: repositories (software.yml)", len(items))
    cover("Software and Data: publication archives (bib `repo`)", len(repos))
    if not items and not repos:
        return
    b.section2("Software and Data")
    for kind in sorted(groups, key=lambda k: (k != "Software", k != "Data", k)):
        b.section3(kind)
        rows = sorted((repository_row(r) for r in groups[kind]), key=lambda r: r[0], reverse=True)
        b.plain([segs for _, segs in rows])
    if repos:
        b.section3("Code and Data Archives for Publications")
        b.numbered([software_data_row(e) for e in repos])


def publications_section(b, data):
    papers = data.bib("my-papers.bib")
    b.heading("Scholarship")
    b.section2("Publications")
    b.note([Seg("CLAS * System:  * = Senior Author, Major Contribution,  ** = Secondary Contribution,  "
                "*** = Equal Contribution,  **** = Minor Contribution", b=True)], size=16)
    if any(advisee_lookup(e) for e in papers):
        b.note([Seg(ADVISEE_LEGEND, u=True)], size=16, space_before=80)
    arts = by_recent([e for e in papers if e.entry_type == "article"])
    b.section3("Refereed Articles")
    b.numbered([journal_entry(e) for e in arts])
    cover("Publications: Refereed Articles", len(arts))
    unpub = by_recent([e for e in papers if e.entry_type == "unpublished"])
    if unpub:
        b.section3("Preprints and Manuscripts Under Review")
        b.numbered([simple_entry(e) for e in unpub])
    cover("Publications: Preprints and Manuscripts Under Review", len(unpub))
    reports = by_recent([e for e in papers if e.entry_type in ("techreport", "misc")])
    if reports:
        b.section3("Technical Reports and Public Comments")
        b.numbered([simple_entry(e) for e in reports])
    cover("Publications: Technical Reports and Public Comments", len(reports))
    software_data_section(b, data, papers)


def money(s):
    s = clean(s)
    return s if s.startswith("$") else f"${s}"


def grant_status(g):
    st = clean(g.get("status", "")).lower()
    if st == "pending":
        return "pending"
    if st in ("unfunded", "not funded", "declined"):
        return "unfunded"
    return "funded"


def grant_personnel(g):
    """Names only people other than you as PI. Nothing when you are the PI."""
    role = clean(g.get("role", ""))
    short = "Co-PI" if "co-" in role.lower() else "PI"
    pers = []
    if g.get("PI") and clean(g["PI"]).split()[-1] != OWN_LAST:
        pers = [f"PI: {clean(g['PI'])}", f"{short}: A. Pollack"]
    elif g.get("student"):
        pers = ["PI: A. Pollack"]  # name yourself when a student is listed, as in Dannenberg's CV
    if g.get("student"):  # undergraduate research awards: "Student: A. Strahorn"
        pers.append(f"Student: {clean(g['student'])}")
    if g.get("personnel"):  # optional: free text, e.g. "Co-PI: Jane Doe"
        pers += [x.strip() for x in clean(g["personnel"]).split(";") if x.strip()]
    return pers


def grants_section(b, data):
    grants = data.yml("grants")["grants"]
    b.section2("Grants and Contracts")
    internal = lambda g: clean(g.get("internal", "")).lower() == "true"
    groups = [("Funded - External", lambda g: grant_status(g) == "funded" and not internal(g)),
              ("Funded - Internal", lambda g: grant_status(g) == "funded" and internal(g)),
              ("In Review / Pending", lambda g: grant_status(g) == "pending"),
              ("Not Funded", lambda g: grant_status(g) == "unfunded")]
    for label, pred in groups:
        items = [g for g in grants if pred(g)]
        if not items:
            continue
        b.section3(label)
        items = sorted(items, key=lambda g: sort_key_recent(g), reverse=True)
        people = [grant_personnel(g) for g in items]
        show_people = any(people)  # drop the column when you are PI on every grant in the group
        head = [[T("Years", b=True)], [T("Amount", b=True)], [T("Source / Award#", b=True)]]
        if show_people:
            head.append([T("Personnel", b=True)])
        head.append([T("Title", b=True)])
        rows = [head]
        for g, pers in zip(items, people):
            award = clean(g.get("number", ""))  # optional: not every grant has one
            program = clean(g.get("award", ""))  # optional: program name, e.g. ICRU
            src = T(clean(g["funder"]) + (f" ({program})" if program else "") + (f" #{award}" if award else ""))
            if g.get("amount"):
                amount = [T(money(g["amount"]))]
            else:
                amount = TODO("amount", "grants.yml: `amount` missing", clean(g["title"])[:50])
                amount = [amount]
            if g.get("ui_amount"):
                amount = [T(f"UI: {money(g['ui_amount'])}"), T(f"Total: {money(g['amount'])}")]
            row = [[T(years_range(g["start"], g["end"]))], amount, [src]]
            if show_people:
                row.append([[Seg(p)] for p in pers])
            row.append([T(clean(g["title"]))])
            rows.append(row)
        widths = [1000, 1300, 2100, 2000, 3600] if show_people else [1000, 1300, 2400, 5500]
        b.table(widths, rows, indent=720, borders=True, header_row=True, cell_style=None, size=20)
    cover("Grants and Contracts", len(grants))


TALK_KEY = lambda t: (year_of(t.get("year", "")), month_num(t.get("month", "")))


SCOPE_ORDER = ["international", "national", "regional", "state", "university", "department", "local"]


def scope_rank(label):
    first = label.split(" - ")[0].lower()
    return SCOPE_ORDER.index(first) if first in SCOPE_ORDER else len(SCOPE_ORDER)


def presentations_section(b, data):
    b.section2("Invited Lectures and Conference Presentations")
    talks = data.yml("talks")["talks"]
    conf = data.bib("conferences.bib")
    missing = []

    def talk_row(t):
        title = T(clean(t["title"])) if not t.get("link") else [Seg(clean(t["title"]), link=t["link"], color="0000FF", u=True)]
        loc = f" {clean(t['location'])}," if t.get("location") else ""
        rest = ""
        if t.get("event"):
            rest += f" {clean(t['event'])},"
        rest += f" {clean(t['org'])}.{loc} {clean(t.get('month', ''))} {t['year']}.".replace(" ,", ",")
        punct = "" if clean(t["title"])[-1:] in ".?!" else "."
        return (T(t["year"]), T(OWN_IN_TEXT + " ", b=True) + title + T(punct + rest))

    def conf_row(e):
        segs = author_segments(bfield(e, "author"), advisee_lookup(e))
        segs += T(" " if segs and segs[-1].text.endswith(".") else ". ")
        segs += T(end_sentence(bfield(e, "title")))
        loc = bfield(e, "location")
        if loc:
            segs += T(" " + end_sentence(loc))
        return (T(bfield(e, "year")), segs)

    groups = OrderedDict()  # label -> list of (sortkey, row)
    for t in talks:
        scope = clean(t.get("scope", "")).title()
        typ = clean(t.get("type", "")) or "Invited Talk"
        label = f"{scope} - {typ}" if scope else "Invited Talks"
        if not scope:
            missing.append(f"talk: {clean(t['title'])[:40]} {t['year']}")
        groups.setdefault(label, []).append((TALK_KEY(t), talk_row(t)))
    typenames = {"presentation": "Oral", "poster": "Poster", "panel": "Panel"}
    for e in conf:
        kw = bfield(e, "keywords")
        if kw not in typenames:
            continue
        scope = bfield(e, "scope").title()
        if scope:
            label = f"{scope} - {typenames[kw]}"
        else:
            label = {"presentation": "Conference Presentations", "poster": "Conference Posters",
                     "panel": "Conference Panels"}[kw]
            missing.append(f"conference: {e.key}")
        groups.setdefault(label, []).append(((year_of(bfield(e, 'year')), month_num(bfield(e, 'month'))), conf_row(e)))

    cover("Invited Lectures", len(talks))
    cover("Conference Presentations", sum(len(v) for k, v in groups.items()) - len(talks))
    if any(advisee_lookup(e) for e in conf):
        b.note([Seg(ADVISEE_LEGEND, u=True)], size=16, space_before=80)
    if missing:
        gap("scope missing (add `scope:` to talks.yml entries and conferences.bib entries to group as 'International - Oral', etc.)",
            f"{len(missing)} entries")
        b.note([Seg("[TODO: group by scope once `scope` is recorded (talks.yml, conferences.bib)]", hl="yellow")])
    for label in sorted(groups, key=lambda l: (scope_rank(l), l)):
        rows = [r for _, r in sorted(groups[label], key=lambda x: x[0], reverse=True)]
        b.section3(label)
        b.entries(rows)
    b.rule()


DEPT = "School of Earth, Environment, and Sustainability, University of Iowa"

# Service scopes in print order. The key is what `scope:` holds in service.yml;
# "policy" is a custom scope beyond the template's five.
SCOPE_LABELS = OrderedDict([
    ("profession", "Profession"),
    ("policy", "Policy and Practice Engagement"),
    ("department", "Department"),
    ("college", "College"),
    ("university", "University"),
    ("community", "Community"),
])
SCOPE_ALIASES = {"policy and practice engagement": "policy", "policy and practice": "policy"}

# Subheadings under Profession, in print order (set `category:` on a service entry).
# "Manuscript Review" is built from data/reviews.yml, not service.yml.
PROFESSION_ORDER = ["Grant and Proposal Review", "Manuscript Review",
                    "Conference and Session Organization", "Community of Practice Service"]


def service_row(e):
    role = clean(e.get("role", ""))
    title = clean(e["title"])
    org = clean(e.get("org", ""))
    scope = clean(e.get("scope", "")).lower()
    if not org and scope == "department":
        org = DEPT
    segs = T(f"{role}, ") + T(title) if role else T(title)  # no bold in service rows
    if org:
        segs += T(f", {org}")
    date = years_range(e.get("start", ""), e.get("end", ""))
    return sort_key_recent(e), T(date), segs + T(".")


def service_rows(items):
    rows = sorted((service_row(e) for e in items), key=lambda r: r[0], reverse=True)
    return [(d, x) for _, d, x in rows]


def service_section(b, data):
    entries = data.yml("service")
    entries = [e for e in entries if "clas" not in clean(e.get("hide_from", "")).lower()]
    b.heading("Service")
    buckets = OrderedDict((k, []) for k in SCOPE_LABELS)
    for e in entries:
        scope = clean(e.get("scope", "")).lower()
        scope = SCOPE_ALIASES.get(scope, scope)
        if not scope:
            gap("service.yml: `scope` missing (profession, policy, department, college, university, community)",
                clean(e["title"])[:60])
            scope = "profession"
        e = dict(e, scope=scope)
        buckets.setdefault(scope, []).append(e)

    for scope, items in buckets.items():
        label = SCOPE_LABELS.get(scope, scope.title())
        if scope == "profession":
            profession_block(b, data, label, items)
            continue
        if not items:
            continue
        b.section2(label)
        b.entries(service_rows(items))
        cover(f"Service: {label}", len(items))

    # Media
    media = data.yml("media")["media"]
    b.section2("Media Contributions")
    rows = []
    for m in sorted(media, key=lambda m: m.get("date", ""), reverse=True):
        title = clean(m["title"])
        t_segs = [Seg(title, link=m["url"], color="0000FF", u=True)] if m.get("url") else T(title)
        pub = clean(m.get("publication", ""))
        segs = T(pub) + T(": ") + t_segs + T(".")
        if m.get("annotation"):  # optional: what the coverage was (interview, research covered, ...)
            segs += T(" " + end_sentence(clean(m["annotation"])))
        rows.append((T(str(m["date"])[:4]), segs))
    b.entries(rows)
    cover("Media Contributions", len(rows))


def profession_block(b, data, label, items):
    cats = OrderedDict()
    for e in items:
        cats.setdefault(clean(e.get("category", "")) or "Other Professional Service", []).append(e)
    reviews = data.yml("reviews", required=False)
    has_reviews = bool(reviews and (reviews.get("undated") or any(k.isdigit() for k in reviews)))
    order = [c for c in PROFESSION_ORDER if c in cats or (c == "Manuscript Review" and has_reviews)]
    order += [c for c in cats if c not in order and c != "Other Professional Service"]
    if "Other Professional Service" in cats:
        order.append("Other Professional Service")
    b.section2(label)
    for cat in order:
        b.section3(cat)
        if cat == "Manuscript Review":
            pr = data.yml("peerreview", required=False)
            reviews_rows(b, reviews, (pr or {}).get("peerreview"))
        if cat in cats:
            b.entries(service_rows(cats[cat]))
    cover("Service: Profession", len(items))
    cover("Service: Manuscript Review (reviews.yml)", len(reviews_list(reviews)))


def parse_review(entry):
    """'Earth's Future (2)' -> ("Earth's Future", 2); a plain name counts once."""
    m = re.fullmatch(r"(.*?)\s*\((\d+)\)", clean(entry))
    return (m.group(1), int(m.group(2))) if m else (clean(entry), 1)


def reviews_list(reviews):
    out = []
    for k, v in (reviews or {}).items():
        if k.isdigit() or k == "undated":
            out += v or []
    return out


def reviews_rows(b, reviews, peerreview=None):
    rows = []
    for year in sorted((k for k in reviews if k.isdigit()), reverse=True):
        c = Counter()
        for j in reviews[year]:
            name, n = parse_review(j)
            c[name] += n
        names = ", ".join(f"{j} ({n})" if n > 1 else j for j, n in sorted(c.items()))
        rows.append((T(f"{year} ({sum(c.values())})"), T(names + ".")))
    undated = reviews.get("undated") or []
    reviewed = {parse_review(j)[0] for j in reviews_list(reviews)}
    missing = sorted(j["journal"] for j in (peerreview or []) if clean(j["journal"]) not in reviewed)
    if missing:
        gap("peerreview.yml journals that are in no year of reviews.yml", ", ".join(missing))
    if undated:
        rows.append((TODO("years", "reviews.yml: years needed", f"{len(undated)} journals are still under `undated`"),
                     T(", ".join(sorted(clean(j) for j in undated)) + ".")))
    b.entries(rows)


COVERAGE_FILE = os.path.join("build-docs", "CLAS-SECTION-COVERAGE.md")

# CLAS template sections that this repo has no data source for (see build-docs/CLAS-CV-PLAN.md)
NOT_TRACKED = [
    "Post Graduate Education (the postdoc is listed under Professional and Academic Positions)",
    "Licensures and Certifications",
    "Innovations in Teaching",
    "Professional Mentoring",
    "Professional Development Activities (dropped for now)",
    "Other publication categories (books, chapters, abstracts, ...)",
]


def write_coverage():
    """Running record of which CLAS sections were printed and which were empty (omitted)."""
    os.makedirs(os.path.dirname(COVERAGE_FILE), exist_ok=True)
    lines = ["# CLAS section coverage", "",
             f"Written by `generate_clas_cv.py` on {datetime.date.today().isoformat()}. "
             "Sections with no entries are omitted from the CV.", "",
             "| Section | Entries | In the CV |", "|---|---|---|"]
    for section, n in COVERAGE.items():
        lines.append(f"| {section} | {n} | {'yes' if n else 'omitted (no entries)'} |")
    lines += ["", "## CLAS template sections with no data source in this repo", ""]
    lines += [f"* {x}" for x in NOT_TRACKED]
    with open(COVERAGE_FILE, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {COVERAGE_FILE}")


def set_header(doc, data):
    p = data.person
    initial = p["first_name"][0] + "."
    hdr = doc.sections[0].header
    for para in hdr.paragraphs:
        for r in para.runs:
            if "[" in r.text:
                r.text = f"{p['last_name']}, {initial} Page "


def main():
    data = Data()
    b = Builder(TEMPLATE)
    header_block(b, data)
    education_section(b, data)
    teaching_section(b, data)
    publications_section(b, data)
    grants_section(b, data)
    presentations_section(b, data)
    service_section(b, data)
    set_header(b.doc, data)
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    b.doc.save(OUTPUT)
    print(f"Wrote {OUTPUT}")
    write_coverage()
    if GAPS:
        print("\nData still needed (shown as yellow [TODO] in the document where applicable):")
        for cat, details in GAPS.items():
            extra = ""
            if details:
                shown = ", ".join(details[:4])
                more = f" (+{len(details) - 4} more)" if len(details) > 4 else ""
                extra = f"  -> {shown}{more}"
            print(f"  - {cat}{extra}")


if __name__ == "__main__":
    sys.exit(main())
