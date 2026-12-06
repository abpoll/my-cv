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
TEMPLATE = os.path.join("templates", "CLAS-Standard-CV-template.docx")
OUTPUT = os.path.join("docs", "Pollack-CLAS-CV.docx")
OWN_LAST = "Pollack"
OWN_IN_TEXT = "Pollack, A."

GAPS = OrderedDict()  # gap category -> list of details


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


def author_segments(raw):
    segs = []
    names = split_authors(raw)
    for i, n in enumerate(names):
        last, ini = format_author(n)
        text = f"{last}, {ini}" if ini else last
        segs += T(text, b=(last == OWN_LAST))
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
            rpr += '<w:u w:val="single"/>'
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

    def heading(self, text):
        self.add(self.para_xml(T(text), style="heading", keep_next=True, left=0, size=26))

    def section2(self, text):
        self.add(self.para_xml(T(text, b=True), style="section2", keep_next=True,
                               left=0, first_line=0))

    def section3(self, text):
        self.add(self.para_xml(T(text, b=True, i=True), style="section3", keep_next=True, left=0))

    def label(self, text):
        self.add(self.para_xml(T(text, b=True), keep_next=True))

    def note(self, segs):
        self.add(self.para_xml(segs, style="section2", left=0, first_line=0, size=20))

    def table(self, widths, rows, indent=745, borders=False, header_row=False,
              cell_style=None, size=None, hanging=False):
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
                for p in cell:
                    jc = None
                    if isinstance(p, tuple):
                        jc, p = p
                    kw = dict(style=cell_style, size=size, jc=jc)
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

    def entries(self, rows):
        """Two-column 'date | details' table as in the CLAS template."""
        if not rows:
            return
        trows = []
        for date, details in rows:
            if details and not isinstance(details[0], list):
                details = [details]
            trows.append([[date], details])
        self.table([1710, 8478], trows, indent=745, cell_style="section2", size=22)

    def numbered(self, rows):
        """Publication-style table: number | entry."""
        if not rows:
            return
        trows = []
        for n, segs in enumerate(rows, 1):
            trows.append([[T(f"{n}.")], [segs]])
        self.table([641, 9644], trows, indent=727, cell_style=None, size=None)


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


def sort_key_recent(entry, start="start", end="end"):
    e = str(entry.get(end, ""))
    e_year = 9999 if e.lower() == "present" else year_of(e)
    return (e_year, year_of(entry.get(start, "")))


def header_block(b, data):
    p = data.person
    clas = data.config.get("clas", {}) or {}
    today = datetime.date.today()
    run_date = f"{today.strftime('%B')} {today.day}, {today.year}"
    b.add(b.para_xml(T(f"{p['first_name']} {p['last_name']}"), style="Subtitle"))
    b.add(b.para_xml(T(p["department"], b=True), style="Dates", para_bold=True))
    start = clas.get("report_start") or ""
    if not start:
        start_segs = TODO("report start date", "config: clas.report_start")
    else:
        start_segs = T(start)
    b.add(b.para_xml(T("Report includes ") + start_segs + T(f" to {run_date}"), style="Dates"))
    b.add(b.para_xml(T(f"Curriculum Vitae as of {run_date}"), style="Dates"))
    addr = ", ".join(x for x in [p["address"].get("line1", ""), p["university"], p["address"].get("postcode", "")] if x)
    left = [[(("right", T("Campus Address:", b=True)))], [("right", T("E-mail:", b=True))],
            [("right", T("Web:", b=True))]]
    right = [[T(addr)], [LINK("mailto:" + p["email"], p["email"])], [LINK(p["web"], p["web"])]]
    rows = [[[left[i][0]], [right[i][0]]] for i in range(3)]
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

    # Honors
    awards = data.yml("awards")["awards"]
    awards = sorted(awards, key=lambda a: -year_of(a["year"]))
    b.section2("Honors and Awards")
    b.entries([(T(a["year"]), T(clean(a["title"]), b=True) + T(f", {clean(a['org'])}")) for a in awards])

    # Memberships
    mem = data.yml("memberships", required=False)
    b.section2("Memberships")
    if mem:
        mem = sorted(mem, key=lambda m: -year_of(m.get("start", "")))
        b.entries([(T(years_range(m.get("start", ""), m.get("end", "present"))), T(clean(m["name"]))) for m in mem])
    else:
        b.note(TODO("add entries to data/memberships.yml (name, start, end)", "data/memberships.yml has no entries"))
    b.rule()


SEMESTER_ORDER = {"Spring": 1, "Summer": 2, "Fall": 3, "Winter": 0}


def term_key(c):
    return (year_of(c.get("year", "")), SEMESTER_ORDER.get(c.get("semester", ""), 0))


def teaching_table(b, courses, require_enrollment):
    groups = OrderedDict()
    for c in sorted(courses, key=term_key, reverse=True):
        groups.setdefault((c["title"], c.get("course", "")), []).append(c)
    rows = [[[T("Term", b=True)], [T("Course#", b=True)], [T("Title", b=True)],
             [("center", T("Final Enrollment", b=True))]]]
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
        role = clean(items[0].get("role", ""))
        title_segs = T(clean(title))
        if role and not require_enrollment:
            title_segs += T(f", {role}")
        elif role and role.lower() not in ("primary instructor",):
            title_segs += T(f", {role}")
        elif role:
            title_segs += T(f", {role}")
        code = clean(course)
        if require_enrollment and " " in code:
            code = code.replace(" ", ":", 1)
        rows.append([terms, [T(code)], [title_segs], enr])
    b.table([1728, 1500, 4800, 1530], rows, indent=720, borders=True, header_row=True,
            cell_style=None, size=None)


def teaching_section(b, data):
    classes = data.yml("teaching")["classes"]
    b.heading("Teaching")
    b.section2("Courses Taught at the University of Iowa")
    iowa = [c for c in classes if c["university"] == "University of Iowa"]
    teaching_table(b, iowa, True)
    others = [c for c in classes if c["university"] != "University of Iowa"]
    if others:
        b.label("Additional Courses Taught")
        by_univ = OrderedDict()
        for c in sorted(others, key=term_key, reverse=True):
            by_univ.setdefault(c["university"], []).append(c)
        for univ, items in by_univ.items():
            b.note(T(clean(univ), i=True))
            teaching_table(b, items, False)
    b.section2("Student Mentoring")
    mentoring_section(b, data)
    b.rule()


MENTOR_TYPES = ["Postdoctoral", "Graduate", "Undergraduate", "Independent Study"]


def mentoring_section(b, data):
    adv = data.yml("advising")["advising"]
    no_months = []
    for t in MENTOR_TYPES:
        items = [a for a in adv if a["type"] == t]
        if not items:
            continue
        items = sorted(items, key=sort_key_recent, reverse=True)
        b.section3(t)
        rows = []
        for a in items:
            end = clean(a.get("end", ""))
            status = "In progress" if end.lower() == "present" else "Completed"
            role = clean(a.get("role", ""))
            if a.get("degree"):
                role = f"{clean(a['degree'])} {role}".strip()
            if "capstone" in role.lower() or clean(a.get("project", "")).lower() == "true":
                who = clean(a["name"])
            else:
                who = last_first(a["name"])
            field = clean(a.get("field", ""))
            det = T(who, b=True) + T(f", {field}, {clean(a['university'])}; {role}; {status}")
            if not a.get("start_month"):
                no_months.append(clean(a["name"]))
            date = f"{mon_year(a['start'], a.get('start_month', ''))} - {mon_year(a['end'], a.get('end_month', ''))}"
            rows.append((T(date), det))
        b.entries(rows)
    for name in no_months:
        gap("advising.yml: `start_month` / `end_month` missing (CLAS rows use Mon YYYY)", name)


CONTRIB = {"lead": "*", "senior": "*", "secondary": "**", "equal": "***", "minor": "****"}


def marker(entry):
    c = bfield(entry, "contribution").lower()
    if c in CONTRIB:
        return T(CONTRIB[c] + " ")
    if c:
        return T(c + " ")
    return TODO("*", "bib: `contribution` missing (lead/senior/secondary/equal/minor)", entry.key)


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
    segs = marker(entry) + author_segments(bfield(entry, "author"))
    segs += T(f" ({bfield(entry, 'year')}). " + end_sentence(bfield(entry, "title")) + " ")
    journal = bfield(entry, "journal")
    vol, num, pages = bfield(entry, "volume"), bfield(entry, "number"), bfield(entry, "pages")
    if vol in ("0", ""):
        vol = num = ""
    if re.fullmatch(r"0+[–-]0+", pages or ""):
        gap("bib: placeholder volume/pages", entry.key)
        pages = ""
    segs += T(journal, i=True)
    if vol:
        segs += T(f", {vol}" + (f"({num})" if num else ""))
    if pages:
        segs += T(f", {pages}")
    segs += T(".")
    return segs + link_segs(entry)


def simple_entry(entry):
    segs = marker(entry) + author_segments(bfield(entry, "author"))
    segs += T(f" ({bfield(entry, 'year')}). " + end_sentence(bfield(entry, "title")))
    return segs + link_segs(entry)


def by_recent(entries):
    return sorted(entries, key=lambda e: (year_of(bfield(e, "year")), month_num(bfield(e, "month"))),
                  reverse=True)


def publications_section(b, data):
    papers = data.bib("my-papers.bib")
    b.heading("Scholarship")
    b.section2("Publications")
    b.note(T("CLAS * System:  * = Senior Author, Major Contribution,  ** = Secondary Contribution,  "
             "*** = Equal Contribution,  **** = Minor Contribution"))
    arts = by_recent([e for e in papers if e.entry_type == "article"])
    b.section3("Refereed Articles")
    b.numbered([journal_entry(e) for e in arts])
    reports = by_recent([e for e in papers if e.entry_type in ("techreport", "misc")])
    if reports:
        b.section3("Technical Reports and Public Comments")
        b.numbered([simple_entry(e) for e in reports])
    unpub = by_recent([e for e in papers if e.entry_type == "unpublished"])
    b.section2("Publications In Progress")
    b.section3("Under review")
    b.numbered([simple_entry(e) for e in unpub])
    gap("bib: student/postdoc author marker", "template convention: underline student/postdoc coauthors")


def money(s):
    s = clean(s)
    return s if s.startswith("$") else f"${s}"


def grants_section(b, data):
    grants = data.yml("grants")["grants"]
    b.section2("Grants and Contracts")
    groups = [("Funded - External", lambda g: clean(g.get("status", "")).lower() != "pending" and clean(g.get("internal", "")).lower() != "true"),
              ("Funded - Internal", lambda g: clean(g.get("status", "")).lower() != "pending" and clean(g.get("internal", "")).lower() == "true"),
              ("In Review / Pending - External", lambda g: clean(g.get("status", "")).lower() == "pending")]
    for label, pred in groups:
        items = [g for g in grants if pred(g)]
        if not items:
            continue
        b.section3(label)
        rows = [[[T("Years", b=True)], [T("Amount", b=True)], [T("Source / Award#", b=True)],
                 [T("Personnel", b=True)], [T("Title", b=True)]]]
        for g in sorted(items, key=lambda g: sort_key_recent(g), reverse=True):
            years = years_range(g["start"], g["end"])
            role = clean(g.get("role", ""))
            short = "Co-PI" if "co-" in role.lower() else "PI"
            pers = []
            if g.get("PI"):
                pers.append(f"PI: {clean(g['PI'])}")
                pers.append(f"{short}: A. Pollack")
            else:
                pers.append("PI: A. Pollack")
            award = clean(g.get("number", ""))
            pending = clean(g.get("status", "")).lower() == "pending"
            if award:
                src = T(clean(g["funder"]) + f" #{award}")
            elif pending:
                src = T(clean(g["funder"]))
            else:
                src = T(clean(g["funder"]) + " ") + TODO("award #", "grants.yml: `number` missing", clean(g["title"])[:50])
            amount = [T(money(g["amount"]))]
            if g.get("ui_amount"):
                amount = [T(f"UI: {money(g['ui_amount'])}"), T(f"Total: {money(g['amount'])}")]
            rows.append([[T(years)], amount, [src], [[Seg(p)] for p in pers], [T(clean(g["title"]))]])
        b.table([1000, 1300, 2100, 2000, 3600], rows, indent=720, borders=True, header_row=True,
                cell_style=None, size=20)
    if not any(clean(g.get("ui_amount", "")) for g in grants):
        gap("grants.yml: `ui_amount` (University of Iowa share)", "CLAS lists the UI share; `amount` is shown as the total")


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
        title = T(clean(t["title"]), b=True) if not t.get("link") else [Seg(clean(t["title"]), b=True, link=t["link"], color="0000FF", u=True)]
        loc = f" {clean(t['location'])}," if t.get("location") else ""
        rest = ""
        if t.get("event"):
            rest += f" {clean(t['event'])},"
        rest += f" {clean(t['org'])}.{loc} {clean(t.get('month', ''))} {t['year']}.".replace(" ,", ",")
        return (T(t["year"]), T(OWN_IN_TEXT + " ", b=True) + title + T("." + rest))

    def conf_row(e):
        segs = author_segments(bfield(e, "author"))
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


def guess_scope(e):
    s = clean(e.get("scope", "")).lower()
    if s:
        return s, False
    text = (clean(e.get("title", "")) + " " + clean(e.get("org", ""))).lower()
    if "citi program" in text:
        return "development", True
    if any(k in text for k in ("k-12", "undergraduate research festival", "open house")):
        return "community", True
    if "search committee" in text:
        return "department", True
    if any(k in text for k in ("dartmouth", "irving institute", "thayer")):
        return "university", True
    return "profession", True


def service_row(e):
    role = clean(e.get("role", ""))
    title = clean(e["title"])
    org = clean(e.get("org", ""))
    scope = clean(e.get("scope", "")).lower()
    if not org and scope == "department":
        org = DEPT
        gap("service.yml: `org` missing", title)
    segs = T(f"{role}, ", b=True) + T(title) if role else T(title, b=True)
    if org:
        segs += T(f", {org}")
    date = years_range(e.get("start", ""), e.get("end", ""))
    return sort_key_recent(e), T(date), segs + T(".")


def service_section(b, data):
    entries = data.yml("service")
    entries = [e for e in entries if "clas" not in clean(e.get("hide_from", "")).lower()]
    b.heading("Service")
    buckets = OrderedDict((k, []) for k in ["profession", "department", "college", "university", "community", "development"])
    guessed = []
    for e in entries:
        scope, was_guess = guess_scope(e)
        if was_guess:
            guessed.append(clean(e["title"])[:60])
        e = dict(e, scope=scope)
        buckets.setdefault(scope, []).append(e)
    for title in guessed:
        gap("service.yml: `scope` assigned by script heuristic (add `scope:` to each entry)", title)

    titles = {"profession": "Profession", "department": "Department", "college": "College",
              "university": "University", "community": "Community"}
    for scope, label in titles.items():
        items = buckets.get(scope, [])
        if scope == "profession":
            b.section2(label)
            cats = OrderedDict()
            for e in sorted(items, key=sort_key_recent, reverse=True):
                cats.setdefault(clean(e.get("category", "")), []).append(e)
            if any(cats):  # at least one entry has a category: use subheadings
                for cat, es in sorted(cats.items(), key=lambda kv: (kv[0] == "", kv[0])):
                    b.section3(cat or "Other Professional Service")
                    rows = sorted((service_row(e) for e in es), key=lambda r: r[0], reverse=True)
                    b.entries([(d, x) for _, d, x in rows])
            elif items:
                gap("service.yml: `category` (optional subheadings under Profession: grant panels, journal editor, session organization, ...)", "")
                rows = sorted((service_row(e) for e in items), key=lambda r: r[0], reverse=True)
                b.entries([(d, x) for _, d, x in rows])
            reviews_block(b, data)
            continue
        if not items:
            continue
        b.section2(label)
        rows = sorted((service_row(e) for e in items), key=lambda r: r[0], reverse=True)
        b.entries([(d, x) for _, d, x in rows])
    if not buckets.get("college") and not buckets.get("university"):
        pass

    # Media
    media = data.yml("media")["media"]
    b.section2("Media Contributions")
    rows = []
    for m in sorted(media, key=lambda m: m.get("date", ""), reverse=True):
        title = clean(m["title"])
        t_segs = [Seg(title, link=m["url"], color="0000FF", u=True)] if m.get("url") else T(title)
        pub = clean(m.get("publication", ""))
        rows.append((T(str(m["date"])[:4]), T(pub, b=True) + T(": ") + t_segs + T(".")))
    b.entries(rows)

    # Professional development
    b.section2("Professional Development Activities")
    dev = buckets.get("development", [])
    dev_file = data.yml("development", required=False) or []
    rows = [service_row(e) for e in dev]
    for d in dev_file:
        rows.append((sort_key_recent(d), T(years_range(d.get("start", ""), d.get("end", ""))),
                     T(clean(d["title"]), b=True) + T(f", {clean(d.get('org', ''))}.")))
    rows.sort(key=lambda r: r[0], reverse=True)
    for e in dev:
        if e.get("details"):
            pass
    b.entries([(d, x) for _, d, x in rows])


def reviews_block(b, data):
    reviews = data.yml("reviews", required=False)
    b.section3("Manuscript Reviews")
    if reviews:
        rows = []
        for year in sorted((k for k in reviews if k.isdigit()), reverse=True):
            c = Counter(clean(j) for j in reviews[year])
            names = ", ".join(f"{j} ({n})" if n > 1 else j for j, n in sorted(c.items()))
            rows.append((T(f"{year} ({sum(c.values())})"), T(names + ".")))
        undated = reviews.get("undated") or []
        if undated:
            rows.append((T("Earlier"), T(", ".join(sorted(clean(j) for j in undated)) + ".")))
            gap("reviews.yml: years needed", f"{len(undated)} journals are still under `undated`")
        b.entries(rows)
    else:
        pr = data.yml("peerreview")["peerreview"]
        names = sorted(clean(p["journal"]) for p in pr)
        b.entries([(TODO("years", "data/reviews.yml missing (per-year manuscript reviews)"), T(", ".join(names) + "."))])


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
