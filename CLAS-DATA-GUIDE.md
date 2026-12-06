# CLAS CV data guide: what to record and where

`pixi run build-clas` writes `docs/Pollack-CLAS-CV.docx`. Anything the data does not contain yet shows up as a yellow `[TODO: ...]` in the document and in the list printed at the end of the run. Work through the list below; each field you add makes a TODO disappear on the next build.

## Ground rules (so the LaTeX CV does not change)

* The LaTeX template only reads keys it knows. Adding an **optional new key** to an existing entry, or adding a **new file**, never changes the LaTeX output.
* Do not rename or remove existing keys, and keep years as 4-digit values.
* New **entries** in an existing file (for example a pending grant, or a committee that should not be on the professional CV) do appear in the LaTeX CV, unless the template filters them. Where that matters this guide says so.
* After any edit: `pixi run build-cv`, then `git diff docs/Pollack-CV.tex`. The diff should show only what you meant to change. Then `pixi run build-clas`.
* All YAML values are read as text, so `enrollment: 24` and `start_month: 8` are fine.

## What the first draft already does with your data

* Higher education, positions, honors: from `education.yml`, `appointments.yml`, `awards.yml`.
* Teaching: `teaching.yml` (Iowa courses in one table; other institutions below). Course numbers for Iowa print as `SEES:4770`.
* Mentoring: grouped by `type` from `advising.yml`, with Completed or In progress from `end`.
* Publications: refereed articles, reports and public comments, and preprints from `my-papers.bib`.
* Grants: `grants.yml`. Presentations: `talks.yml` and `conferences.bib` (panels use `keywords = "panel"`). Media: `media.yml`.
* Service: `service.yml`. Entries without a `scope` get a **guessed** scope from keywords (K-12 and festival events: community; search committees: department; Dartmouth and Irving: university; CITI: professional development; everything else: profession). The guess is listed in the run output; recording `scope` replaces it.
* Assumptions to confirm: the "Report includes" start date (`clas.report_start` in `_config.yml`, currently January 1, 2016), the postdoc is listed under Professional and Academic Positions, and presentations show the year only.

## Checklist (suggested order)

| # | Do this | File | Effort | Fixes |
|---|---|---|---|---|
| 1 | Rebuild peer review as per-year records | `data/reviews.yml` (started) | Medium: needs your records | Manuscript Reviews |
| 2 | Add `scope`, `role`, `org` to every service entry (and optionally `category`) | `data/service.yml` | Low | Service grouped as CLAS expects |
| 3 | Add `enrollment` per term | `data/teaching.yml` | Low | Teaching table |
| 4 | Add `contribution` to every paper, preprint, and report | `bibliography/my-papers.bib` | Low-medium | `*` markers on every publication |
| 5 | Add `scope` to talks and conferences | `talks.yml`, `conferences.bib` | Low-medium | "International - Oral", "Department - Colloquium", ... |
| 6 | Add months (and `status` where useful) | `data/advising.yml` | Low | "Aug 2021 - Jul 2026" |
| 7 | Add `number`, `ui_amount`, `status` to grants; add pending proposals | `data/grants.yml` | Low | Award numbers, UI share, pending group |
| 8 | Fill in memberships and professional development | `memberships.yml`, `development.yml` (stubs created) | Low | Two empty sections |
| 9 | Decide the report window | `_config.yml` | Trivial | Header date |
| 10 | Optional: mark student/postdoc coauthors; add software and dataset entries; media annotations | bib, `media.yml` | Medium | Underlines, extra publication sections |

## Field specifications and examples

### `bibliography/my-papers.bib`: `contribution`

Add to every `article`, `unpublished` (preprint), `techreport`, and `misc` entry.

```bibtex
@ARTICLE{Pollack2025-unsafe,
  ...
  contribution = {lead},
}
```

Values and the CLAS marker the script prints:

| `contribution` | Marker | CLAS meaning |
|---|---|---|
| `lead` | `*` | Senior author, major contribution (led the work) |
| `senior` | `*` | Senior author |
| `secondary` | `**` | Secondary contribution |
| `equal` | `***` | Equal contribution |
| `minor` | `****` | Minor contribution |

Store the role, not the asterisks, so the data does not depend on CLAS's current legend. Biber ignores unknown fields (tested: no new warnings and identical LaTeX output). The bibliography is a submodule: commit and push in `bibliography/` first, then commit the updated pointer in `my-cv`.

### `bibliography/conferences.bib`: `scope`

```bibtex
@INPROCEEDINGS{Pollack2026-egu,
  ...
  keywords = "presentation",
  scope = {international},
}
```

Use one of `international`, `national`, `regional`, `state`, `university`, `department`, `local`. The script prints the group as "International - Oral", "National - Poster", "International - Panel". (Keep `keywords` as exactly one of `presentation`, `poster`, `panel`.) Add `refereed = {true}` if you want to track peer-reviewed abstracts (not printed yet).

### `data/talks.yml`: `scope`, `type`

```yaml
- title: "Quantifying and managing climate risks and inequitable outcomes"
  event: "Joint Iowa Flood Center/Civil and Environmental Engineering Seminar"
  org: "University of Iowa"
  scope: university          # international, national, regional, state, university, department, local
  type: Seminar              # Colloquium, Seminar, Workshop, Webinar, Keynote, ...
```

The group heading becomes "University - Seminar". Entries without `scope` stay under "Invited Talks".

### `data/teaching.yml`: `enrollment`

```yaml
- title: Environmental Justice
  course: SEES 4770
  university: University of Iowa
  role: Primary Instructor
  semester: Spring
  year: 2026
  enrollment: 24
```

One number per term entry. The script stacks terms of the same course into one row, as in the example CV. Other institutions do not need enrollment.

### `data/advising.yml`: months, optional flags

```yaml
- name: Julian Gutierrez
  field: Thayer School of Engineering
  university: Dartmouth College
  role: Research Co-Mentor (with Klaus Keller)
  start: 2023
  start_month: 9          # number or name (Sep)
  end: 2026
  end_month: 5
  type: Undergraduate
  project: true           # optional; use for team/project entries listed by title (not a person's name)
```

The status (Completed or In progress) comes from `end` (`present` means in progress), so you do not need a status field.

### `data/grants.yml`: `number`, `ui_amount`, `status`, `internal`

```yaml
- title: Development of urban flood forecasting services in the Caribbean and in Comoros
  funder: World Meteorological Organization
  PI: Humberto Vergara
  role: Co-Principal Investigator
  start: 2026
  end: 2026
  amount: 1,201,553       # total award
  ui_amount: 150,000      # University of Iowa share (CLAS lists this)
  number: "N360300"       # award or contract number
```

Pending proposals and internal awards:

```yaml
- title: Example proposal under review
  funder: NOAA
  role: Principal Investigator
  start: 2027
  end: 2029
  amount: 900,000
  status: pending         # grouped under "In Review / Pending - External"
- title: Example internal award
  funder: CLAS
  role: Principal Investigator
  start: 2026
  end: 2026
  amount: 5,000
  internal: true          # grouped under "Funded - Internal"
```

`status: pending` is excluded from the LaTeX CV automatically (a guard was added to `templates/cv.latextemplate`). `internal: true` entries still appear in the LaTeX CV.

### `data/service.yml`: `scope`, `role`, `org`, `category`, `hide_from`

```yaml
- title: "Search Committee: Human Dimensions of Climate Change"
  role: Member
  org: "School of Earth, Environment, and Sustainability, University of Iowa"
  scope: department
  start: 2026
  end: 2026
- title: "Planning Committee, Decision Support Developers Conference"
  role: Co-Chair
  org: "Cooperative Institute for Research to Operations in Hydrology"
  scope: profession
  category: Conference and Workshop Organization   # optional subheading under Profession
  start: 2026
  end: 2027
```

* `scope`: `profession`, `department`, `college`, `university`, `community`, or `development` (professional development).
* `role` is optional but recommended (chair versus member). Many current titles bake the role into the text ("Co-Chair: ..."); split them as you edit entries.
* `category` is optional and used only under Profession. If any Profession entry has a category, the script prints subheadings (for example Grant Panels and Reviews, Journal Editor, Conference and Workshop Organization) and puts uncategorized entries under "Other Professional Service".
* `hide_from: [clas]` (not yet needed) would drop an entry from the Word CV; the LaTeX template does not read `scope`, `category`, `role`, or `hide_from` yet.
* The LaTeX service template prints `title, org. years.`, so every entry needs `org`.

### `data/media.yml`

Optional `annotation` (50 words or less) per item; not printed yet.

### New files

```yaml
# data/memberships.yml
- name: American Geophysical Union
  start: 2019
  end: present
```

```yaml
# data/development.yml
- title: Teaching workshop on inclusive classrooms
  org: University of Iowa Center for Teaching
  start: 2026
  end: 2026
```

CITI training is in `service.yml` today; the script moves it to Professional Development automatically. You can leave it there or move it into `development.yml` (it would then disappear from the LaTeX service list).

## Where a different structure would help (options)

### 1. Peer review: per-year records instead of a flat journal list

The CLAS format (and the example CV) lists manuscript reviews per year with a count, for example "2026 (9): Agricultural and Forest Meteorology (2), Earth's Future, ...". `peerreview.yml` only has journal names, so it cannot produce that.

| Option | Looks like | Strengths | Weaknesses |
|---|---|---|---|
| **A. Year as key, journals listed (recommended)** | `2026:` then `- Water Resources Research` repeated per review | Fast to record: add a line when you finish a review. Counts come from repeats. One place per year. | A journal name repeats across years; typos create new "journals". |
| B. One record per review | `- {journal: WRR, year: 2026}` | Easy to add fields later (manuscript ID, editor); simple to filter. | Longest to type; year repeated. |
| C. Journal as key, list of years | `Water Resources Research: [2024, 2025, 2025]` | Compact; gives the unique alphabetical list directly. | Awkward to add this year's reviews across many keys; harder to see a year at a glance. |

I created `data/reviews.yml` in format A, with all your journals under `undated:`. The professional LaTeX CV keeps reading `peerreview.yml` for now, so nothing breaks. When `reviews.yml` is complete, a small LaTeX template change can build the unique journal list from it, and `peerreview.yml` can be retired. If you prefer B or C, tell me; the script change is small. You will need to reconstruct years from reviewer emails and journal dashboards; until then the CLAS document shows an "Earlier" row with the journals.

### 2. Service: one list with keys, not one file per scope

* **One list with `scope` and optional `category` (recommended):** a single place to add anything; each output decides what to show. Easy to move an entry between scopes.
* **One file per scope** (`service_department.yml`, ...): simple to scan, but entries that move scope or belong to two outputs have to be moved between files, and the LaTeX loader would need each file listed.
* **Nested YAML by scope:** readable, but changes the file's shape, which the current LaTeX template (a flat list) cannot read without edits.

Using a flat list with `scope` also supports your idea of audience-specific CVs: the professional CV can show Profession and Community in full and Department/University compactly, and the CLAS CV shows everything.

### 3. Grants: status key vs. a separate proposals file

* **`status: pending` in `grants.yml` (recommended):** when a proposal is funded you edit one line instead of moving the entry. The LaTeX template now ignores pending entries, so they cannot leak onto the professional CV.
* **A separate `proposals.yml`:** zero risk to the LaTeX CV and easy to reason about, but you move the entry to `grants.yml` when it is funded, and the CLAS script has to read both files.

For the University of Iowa share, `ui_amount` next to `amount` is the least disruptive. If you later have many multi-institution awards, a `personnel:` list (name and role for each person) would be more accurate than the current `PI` plus `role` pair, but it changes the shape the LaTeX template reads, so do it only if needed.

### 4. Teaching: keep one entry per term

The example CV stacks several terms of the same course in one row. Keeping one entry per term (current format) is easiest to record and does not affect LaTeX; the script does the stacking.

### 5. Advising: dates

* **`start_month` / `end_month` beside the existing years (recommended):** the LaTeX template keeps printing years only.
* **Putting `2023-08` into `start`:** one key, but the LaTeX CV would print "2023-08--2025-05" until its template formats dates.

### 6. Student and postdoc coauthors

The example CV underlines student and postdoc coauthors, which signals mentoring. Options: a bib field such as `studentauthors = {Bhaduri, Son, Sarazen}` (last names; simple; works for every output), or marking names inside the `author` field (breaks name parsing; not recommended). Not implemented yet; tell me when you want it, and it could also apply to the LaTeX CV.

### 7. Software and datasets

The example CV has Software and Data sections. If you have citable software releases (for example UNSAFE) or datasets, add them as `@software` or `@dataset` bib entries (with `doi` or `url`). LaTeX ignores types it does not print, so this is safe; the script needs a small addition to print them.

### 8. Scope of the whole record

CLAS CVs list the full record. The "Report includes" start date is only a label: set `clas.report_start` in `_config.yml` to the date you want to display.

## Open questions for you

* Is "lead" in `contribution` first or corresponding author, or "led the work"?
* Which scope for: the Pennsylvania flood disclosure workshop, the Massachusetts Technical Advisory Group, and the EDF workshops? (They are policy and practice engagement; a custom scope would also work.)
* Should the Festival judging (University of Iowa event) stay under Community, as you suggested?
* Do you want Dartmouth service (Irving seminar, Feldberg panel) listed under University or in a separate "Prior institution" group?
