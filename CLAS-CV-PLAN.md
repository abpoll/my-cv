# Plan: generate the yearly CLAS Standard CV (.docx) from this repo

**Status:** planning. No generator code exists yet. One colleague example has arrived (see below); development starts after more examples and the tooling decision.

## Goal

Produce the University of Iowa CLAS Standard CV, a Word (`.docx`) file required for annual reviews, merit, and promotion, from the same data that already builds the professional LaTeX CV. A new year should mean: update data, run one command, review the `.docx`.

## What CLAS requires (as stated)

* Only the CLAS Standard CV is accepted for promotions, annual reviews, merit raises, and other evaluations (since fall 2021). The old APR (Digital Measures) system was discontinued in 2021.
* New faculty "modify your current CV word document to match" the CLAS template (`CLAS-Standard-CV-template.docx`, 2024-05 version).
* Since fall 2024 the "Ten-Day Enrollment" column is no longer required in the teaching chart. The template's teaching table header still reads "Final Enrollment"; whether that column is still expected is unknown.
* No page limit or other instructions have been found. Nothing is entered into an online system.

The wording ("modify your CV to match") suggests a visual match is the standard, not an identical Word structure. The first colleague example confirms this: he customizes the format freely without pushback.

## Decisions so far

1. **Output:** a `.docx` that follows the CLAS template's layout. Sections that do not apply (creative works, patents, performances, and so on) are dropped.
2. **Tool (provisional): Quarto**, chosen for portability, a possible web version for abpoll.github.io, and a reference `.docx` for styles. Fallback if the spike fails: a `python-docx` script over the real CLAS template (proposed `generate_clas_cv.py`). A LaTeX template cannot produce the Word file. The professional LaTeX CV stays as is until after the deadline.
3. **Single source of truth:** extend the existing `data/*.yml` and bibliography rather than keeping a separate data set.
4. **Publications and conferences:** add custom fields directly to the `.bib` entries (see "Data to add"). Tested on a scratch copy: biber raises no new warnings and the LaTeX output is unchanged.
5. **Advising:** do not add per-term entries. The Student Mentoring Summary table is dropped (the colleague example omits it); the detailed list is grouped by degree and role from the existing entries.
6. **Protect the LaTeX CV:** only add optional keys or new files the LaTeX template does not read. After any data edit run `pixi run build-cv` and `git diff docs/Pollack-CV.tex`; the diff should show only intended changes. The exception is deliberate improvements to the professional CV (such as grouping service by scope), which get their own commits.

## Open questions

Answered by the first colleague example (Dannenberg CV and email, December 2026):

| Question | Answer |
|---|---|
| Report window | The header says "Report includes January 1, 2011 to October 31, 2026"; the body lists the **full record**. He always lists the full record unless explicitly asked otherwise. |
| Fidelity to the template | Not a concern. He modifies the CLAS format freely and has "never got pushback": simple tables for teaching and grants, extra subheadings. He copied the table style from another colleague. |
| Separate review CV? | No. He maintains one CV in CLAS format and uses it for everything, because two were too much to maintain. |
| Enrollment column | Still present in a 2026 CV (per-term enrollments listed), so record it. |
| Drop non-applicable sections? | Yes; his CV omits Licensures, Professional Mentoring, creative works, patents, and similar. |
| Mentoring summary by term? | Not in his CV. He lists students by degree and role instead. The "Student Mentoring Summary" table can be dropped, so no aggregation is needed. |

Still open:

| Question | Why it matters | Who to ask |
|---|---|---|
| Do other colleagues format the same way? | More examples confirm which customizations are normal. | Other colleagues; Rachel Spengler if needed |
| Does "lead" mean first or corresponding author, or "led the work"? | Consistency of the `contribution` field. | Adam |
| Do you want the CLAS-format CV to become the single master CV (as in the example), or keep the LaTeX CV separate? | Determines how much effort goes into the Word output versus shared structure. | Adam |

## The template, as inspected

File: `CLAS-Standard-CV-template.docx` (to be copied into `templates/` on the development branch).

* Letter page, 0.5 in margins. Header has a real `PAGE` field.
* Styles: `Subtitle`, `Dates`, `heading`, `section2`, `section3`, `content1`, `desc`.
* About 250 paragraphs and 51 top-level tables. Each entry is a one-row, two-column table (date column about 1.2 in, details about 5.9 in), so adding an entry means cloning a row.
* Fields are bracketed placeholders, for example `[Start Date: Year] - [End Date: Year]`. About 115 paragraphs contain placeholders and about 20 of them are split across several text runs, so fill-in code must handle split runs.
* Blue text marks hyperlink fields (e-mail and web addresses).
* Top block: name, departments, report start/end dates, "Curriculum Vitae as of [Report Run Date]".

## Section map: template to data

Top-level headings in the template: Education and Professional History; Teaching; Scholarship; Grants and Contracts; Invited Lectures and Conference Presentations; Service. "Present now" means the data already exists in this repo.

| Template section | Source | Status / additions |
|---|---|---|
| Post Graduate Education, Higher Education | `education.yml` | Present. The template wants year completed, degree, field, institution, and for the Ph.D. mentor names (in `notes` today). |
| Professional and Academic Positions | `appointments.yml` | Present. |
| Honors and Awards | `awards.yml` | Present. Decide which BU fellowships to include. |
| Memberships | none | New file (for example `memberships.yml`): organization, start/end year. |
| Licensures and Certifications | none | Likely drop unless applicable. |
| Courses Taught at Iowa / Additional Courses | `teaching.yml` | Present. Add `enrollment` per term (still expected; the example lists it). Render as one table: Term, Course#, Title, Final Enrollment. |
| Innovations in Teaching | none | Optional; for example the FAIR analyses module. |
| Student Mentoring Summary | none | Dropped (the example omits it). |
| Student Mentoring (detail) | `advising.yml` | Group by degree and role (Postdoctoral; PhD - Advisor; committee roles; Undergraduate). Add optional start/end months and a status (completed / in progress); data has years only. |
| Professional Mentoring | none | Likely drop unless applicable. |
| Publications: Refereed Articles | `bibliography/my-papers.bib` (`article`) | Add `contribution`; script appends `*` to `****`. |
| Publications In Progress | same (`unpublished`) | Add `contribution`. |
| Other publication categories (books, chapters, reviews, ...) | none | Drop. Technical reports, abstracts, and similar: decide from examples. |
| Areas of Research Interest | `interests.yml` | Present. Template wants "[Interest], [Description]". |
| Grants and Contracts: Current Status | `grants.yml` | Add grant number, status, and months (template format is "MMM yyyy"). |
| Invited Lectures and Conference Presentations | `talks.yml`, `bibliography/conferences.bib` | Group by "[Scope] - [Presentation Type]". Add `scope` and `refereed` to bib entries; add city, state, and country in a structured form if the free-text `location` field is not enough. Panels (`keywords = "panel"`) are a presentation type. |
| Service: Profession, Department, College, University, Community | `service.yml` | Add an optional `scope` key to every entry. See "Reorganizing `service.yml` by scope": first-pass assignments, missing entries (for example the climate governance and policy search committee), and a possible custom scope. |
| Media Contributions | `media.yml` | Template wants an annotation of 50 words or less; add an optional `annotation`. |
| Professional Development Activities | none | New file if wanted (for example workshops and training). |

## Data to add

**Bibliography** (edit in `bibliography/`, commit and push there first, then commit the updated pointer in this repo; the submodule uses SSH after the `.gitmodules` change):

* `contribution` on publications and preprints. Values `lead`, `senior`, `secondary`, `equal`, `minor`. Mapping to the template legend: `lead`, `senior` → `*` (senior author or major contribution); `secondary` → `**`; `equal` → `***`; `minor` → `****`.
* `scope` (`international`, `national`, `regional`, `local`) and `refereed` (`true`/`false`) on conference entries.
* The script prints every entry missing these fields so none is silently left unmarked.

**YAML:** optional keys only, as listed in the section map. Remember the loader reads every value as a string.

## What the Dannenberg example shows (structure to copy)

* **Header:** name, school, report window, run date, then a small contact table (address, phone, e-mail).
* **Tables everywhere.** Education, positions, honors, and memberships use the template's date | details tables. Teaching is one table: Term (multiple terms stacked per course) | Course# | Title | Final Enrollment (one number per term). Grants are one wide table: Years | Amount | Source/Award# | Personnel | Title, in three groups: Funded - External (with a total amount in the heading), Funded - Internal (with total), In Review/Pending - External.
* **Student mentoring** is grouped by degree and role: Postdoctoral; PhD - Advisor; MA - Advisor; PhD - Dissertation Committee Member; MS/MA - Thesis Committee Member; Undergraduate. Each row is "Mon YYYY - Mon YYYY | Last, First, Field, Institution; Completed / In progress".
* **Publications** are split into Refereed Articles, Non-refereed Articles, Refereed Book Chapters, Software, Data (29 entries), then Publications in progress: Under review and Working drafts. Each entry starts with the contribution marker (`*` to `****`). A legend line says "Underlined = student/postdoctoral author", which signals mentoring.
* **Presentations** are grouped as "Scope - Type" (Department - Colloquium; Workshops and Webinars; International - Oral; International - Poster; National - Oral; National - Poster; University - Poster), with student/postdoc presenters underlined.
* **Service** under Profession adds subheadings that are not in the template: External Grant Proposal Panels/Reviews, Internal Grant Proposal Panels/Reviews, Journal Editor, Manuscript Reviews (one row per year with a count and the journals), Workshop/Conference Session Organization. Then Department, College, University, Community.

Implications for this repo:

* Data additions to consider: `enrollment` per term in `teaching.yml`; month-year start/end and a status (completed / in progress) in `advising.yml`; a total amount and grouping (funded external, internal, pending) in `grants.yml`; `scope` and presentation type for talks; per-year manuscript review counts (today `peerreview.yml` lists journals without years).
* Candidate bib additions: a marker for student/postdoc coauthors (for example a field listing their last names) to underline them on every CV.
* Candidate section additions for the repo's publication list: Software and Data (datasets, code releases), if you have them as citable outputs.
* The "Student Mentoring Summary" aggregation described earlier is dropped.

## Tooling options (exploration)

Two colleagues have moved from the same Python + LaTeX starting point. Findings below come from an agent's reading of their public repositories (README, config, workflow, and some templates; not every file), so details marked "not determined" were not checked.

| | Current repo (this one) | Typst (`jdossgollin/my-cv`) | Quarto (`vsrikrish/my-cv`) |
|---|---|---|---|
| Source | YAML + BibTeX submodule | YAML + BibTeX (submodules; data private) | YAML + BibTeX (submodules) |
| Build | Python/Jinja renders `.tex`; XeLaTeX + biber | Python/Jinja (uv) renders `.typ`; `typst compile` | `quarto render` with Lua shortcodes and filters; XeLaTeX (memoir) for PDF, TinyTeX in CI |
| Bibliography | biblatex-publist via biber | Not determined | Lua filter converts BibTeX to CSL-JSON and formats entries; no biber |
| Outputs found | PDF | PDF; Excel grants export | PDF and a single self-contained HTML page from the same source |
| Word (.docx) | none | none found | none found (but Quarto itself can render docx) |
| Install weight | MacTeX + biber | Single Typst binary | Quarto (plus LaTeX for the PDF unless the Typst engine is used) |
| CI | removed | GitHub Actions (tests, build, publish to gh-pages) | GitHub Actions (render and commit PDF/HTML) |

Assessment so far:

* The valuable, portable asset is the **data layer** (YAML + BibTeX, plus the fields added for CLAS). The rendering layer is swappable. Keep the data model tool-agnostic.
* Neither colleague's repo shows a Word output, so the CLAS `.docx` needs its own path whichever PDF tool is used.
* **Typst** would mainly replace the LaTeX/biber toolchain with a faster, simpler one. It does not solve Word output.
* **Quarto** is the only option here that could produce PDF, HTML, and `.docx` from a single source (Quarto/Pandoc can render docx using a reference document for styles). The colleague example says a simplified, table-based CLAS layout is acceptable, which makes Pandoc-style output more viable than first assumed. Untested: how well a reference document reproduces the template's styles and the date | details tables, and how much Lua is needed for CV-style bibliography entries (numbering, bold own name, underlined student authors).
* Switching the PDF pipeline is a larger migration than building the Word output, and the 2-page CV and template were only just stabilized in LaTeX.

Proposed evaluation (time-boxed, after more examples arrive): build the same three sections (education, teaching table, one service scope) in (a) python-docx over the real CLAS template and (b) Quarto to docx with a reference document; compare effort, fidelity, and how each would carry the full record. Decide the PDF pipeline separately.

## Direction: Quarto (provisional), with a spike first

**Why Quarto:** portable (one tool, one install via pixi: `quarto` 1.11.9 is on conda-forge, about 24 MB); one source for Word, HTML, and PDF; a web CV for abpoll.github.io; a reference `.docx` carries fonts, headings, table style, margins, and the page-number header into the Word output; and a second, **public** version with sections removed or styled differently is possible.

**Public version:** keep one data set and decide visibility in two places. (1) Data-level flags (`hide_from` and scope rules, see the service section) so every output filters the same way. (2) Quarto-native options for style and layout differences, such as project profiles (`quarto render --profile public`) and conditional blocks (`content-visible`); confirm exact syntax in the spike.

**How content gets rendered (to decide in the spike):**
* Option A: reuse the approach in `vsrikrish/my-cv` (Lua shortcodes and a Lua bibliography filter). A working reference and a colleague to ask, but the filter has LaTeX and HTML branches and would need a Word branch, and Lua is a new language to maintain.
* Option B: a Python step (inside the `.qmd` as a code cell with `output: asis`, or a pre-render script) that reads the YAML and `.bib` files and emits Markdown (tables, numbered lists). One formatting function then serves Word, HTML, and PDF, with full control over bolding your name, contribution markers, and underlined student authors. Python is already used in this repo.

**Spike (about half a day, go/no-go):** in a throwaway branch or scratch folder, render these from your real data to `.docx` using a reference `.docx` made from the CLAS template, and to HTML:
1. Header block: name, school, report window, run date, contact table.
2. Education and positions as "date | details" tables.
3. Teaching table: Term, Course#, Title, Final Enrollment.
4. Five publications with contribution markers, bold own name, and one underlined student author.
5. One presentation group ("International - Oral") and one service scope.
6. Render the same Markdown with Quarto's Typst format (`format: typst`) to a PDF and check that it looks reasonable. Typst is a PDF engine, separate from the Lua-versus-Python content question: it would replace XeLaTeX and biber (no MacTeX), but it does not affect the Word output. This only informs the post-deadline PDF decision.

Pass criteria, checked in Word: fonts and 0.5 in margins match the template; entry tables look like the template (narrow date column, no stray borders); the header shows a working page number; links work; underline and bold survive; the same Markdown builds a sensible HTML page; a `public` variant omits a chosen section. If it fails, fall back to `python-docx` over the real template.

**Timeline (deadline in a little over a month; confirm the exact date):**
* Week 1: spike and go/no-go. Start filling data fields (tool-independent).
* Weeks 2-3: finish data fields (enrollment, months and status for advising, scopes for service, `contribution` for publications, grant grouping), then build all CLAS sections.
* Week 4: review in Word, fix, compare against the colleague example.
* Last week: buffer. Fallback is to generate about 90% and finish by hand in Word.
* After the deadline: HTML on abpoll.github.io, the public variant, and the decision on the PDF engine.

Data preparation is useful under any tool, so it can start now without waiting for the spike.

## Reorganizing `service.yml` by scope (benefits both CVs)

The CLAS template groups service by scope (Profession, Department, College, University, any other scope, Community), plus Professional Development and Media Contributions. `service.yml` today is one flat list sorted by end year. Organizing it by scope is a better structure for the professional LaTeX CV too, and it is the first piece of this project because both outputs use it. Treat this as a deliberate content improvement, not only a format change.

### Proposed approach

* Add an optional `scope` key to every entry (`profession`, `department`, `college`, `university`, `community`, plus any custom scope below). Adding a key does not change the LaTeX output by itself.
* Then update `templates/cv.latextemplate` so the service section groups by scope, using subsections the way the advising section already does (a scope sort-order filter in `filters.py`, like `sort_universities`). **This intentionally changes the professional CV.** Do it in its own commit so the diff is easy to review.
* Consider splitting free-text titles into `role` and `activity` (for example "Co-Chair" + "CIROH Decision Support Developers Conference Planning Committee"). Many titles currently bake the role into the sentence ("Invited Participant at ..."). The CLAS rows read "[Organization], [Committee], [Role]", so structured fields serve both formats. This is optional; it requires a template update for the LaTeX service section.
* Entries that do not fit a CLAS scope can go to **Professional Development Activities**, or to a **custom scope** (the template allows "[Scope of Service]" as its own section). A custom scope, for example "Policy and Practice Engagement" for work with agencies and decision-makers, is worth considering because that engagement is a strength of the record, especially for CIROH-style audiences.

### Entry shape and audience policy

Proposed fields for each `service.yml` entry:

```yaml
- title: "Search Committee: Human Dimensions of Climate Change"
  role: Member            # CLAS asks for role; chair vs. member matters
  org: "School of Earth, Environment, and Sustainability, University of Iowa"
  scope: department       # lowercase: profession, department, college, university, community, ...
  start: 2026
  end: 2026
  # hide_from: [professional]   # optional override, used rarely
```

* **`org` is required for every entry.** The current LaTeX service template prints `title, org. years.`; without `org` it prints a stray ", ." (a `scope` or `cv` key alone is ignored by the template). CLAS department, college, and university rows also want the institution.
* **Each output decides what to show by scope; an entry-level flag is only an override.** A per-entry flag on every entry is easy to forget and has to be maintained forever; a rule per output is written once. The override is named for its effect (`hide_from`), not `cv: clas`, which does not say whether it means "only" or "also".
* Audience policy (first proposal, to be revised after the colleague examples):

| Output | Service treatment |
|---|---|
| CLAS Standard CV | All scopes, with role, organization, and dates. Service is an evaluated area, so completeness and workload signal matter. |
| Professional CV | Profession and policy/practice entries in full; department, college, and university entries in one compact subsection (an assistant professor's internal service is expected, and it costs a few lines). Switching this policy later is a one-line template change because each entry carries a `scope`. |
| 2-page CV | One summary line (hand-edited). |

* The search committee entry above resolves the earlier `[confirm]` on its unit: department scope. Confirm the `org` wording and role.

### First-pass scope assignments (to review)

| # | Entry | Proposed scope | Note |
|---|---|---|---|
| 1 | Co-Chair, CIROH Decision Support Developers Conference Planning Committee (2026-27) | Profession | |
| 2 | Volunteer Judge, Fall 2026 Undergraduate Research Festival (University of Iowa) | Community | Decision: you want this as community service; it is also a University of Iowa event, so University is the alternative. |
| 3 | Invited Participant, EDF climate risk information workshop (2026) | Profession or policy/practice scope | |
| 4 | SEES Earth Day 2026 DMDU activities (K-12) | Community | Outreach. |
| 5 | NSF HEGS ad hoc reviewer (2026) | Profession | |
| 6 | Program Committee, Society for Decision Making Under Deep Uncertainty (2026) | Profession | |
| 7 | AGU Fall Meeting session co-convener (2025) | Profession | |
| 8 | Invited Subject Matter Expert, Pennsylvania Emergency Management Agency workshop (2025) | Policy/practice scope or Profession | |
| 9 | Invited Participant, EDF equity and benefit-cost analysis workshop (2023) | Profession or policy/practice scope | |
| 10 | Thayer Open House 2025 DMDU activities (K-12) | Community | At Dartmouth. |
| 11 | MACH Student and Postdoc Leadership Council career panel (2025) | Profession | |
| 12 | AGU Fall Meeting session co-convener (2024) | Profession | |
| 13 | Technical Advisory Group Member, Massachusetts EEA flood mapping (2024) | Policy/practice scope, Profession, or Community | Decide from examples. |
| 14 | NSF Cross CoPe Student and Postdoc Planning Committee (2024-25) | Profession | |
| 15 | Invited Panelist, Dartmouth Feldberg Library Open Data Panel (2024) | Prior-institution scope (Dartmouth) | Template allows a custom scope. |
| 16 | Abstract Reviewer, NAREA (2023-24) | Profession | |
| 17 | Notetaker and Rapporteur, MSD workshop equity breakouts (2023) | Profession | |
| 18 | Co-Chair, MACH Student Postdoc Leadership Council (2022-23) | Profession | |
| 19 | Lead, MACH Data Integration Working Group (2022-23) | Profession | |
| 20 | Founder, Irving Institute Research Labs Seminar Group (2022-23) | Prior-institution scope (Dartmouth) | |
| 21 | CITI Social and Behavioral Research - Basic (2022-25) | Professional Development | Training, not service. |
| 22 | Session Chair, AERE 2020 (Property Values, Flood Risk) | Profession | |

### Entries to add

* **Search committee** for a tenure-track position in climate governance and policy. [confirm: unit (department, college, or university), role, and year.]
* Department, college, and university committee work at Iowa (graduate admissions, curriculum, faculty search, task forces). [confirm: list every committee since starting at Iowa.]
* Peer review: one profession-scope entry summarizing journal reviewing (the full list is in `peerreview.yml`), and a separate NSF panel or review entries if applicable.
* K-12 and community events not yet recorded (talks, school visits, public events). [confirm: list.]
* Public engagement that fits **Media Contributions** (interviews, public talks, op-eds) and is not already in `media.yml`.

## Ideas from the CLAS template for the professional LaTeX CV

The CLAS structure suggests several improvements to the professional CV, independent of the Word output:

* **Service grouped by scope** with subsection headings (above).
* **Memberships** (professional societies, with years) as a short section.
* **Professional development** (training, workshops attended) separate from service.
* **Grants with status** (current vs. completed), grant numbers, and month ranges.
* **Presentations grouped by scope** (international, national, regional, local) in addition to presentation type.
* **A mentoring summary** by year, produced from `advising.yml`, in addition to the detailed list.
* **Contribution markers** on publications (for example bold or a marker for lead and senior authorship), driven by the new `contribution` bib field.
* Dropping sections that do not apply (already decided for the Word CV).

Each of these changes the professional CV and should be a separate, reviewable commit.

## Known data issues to fix first

* `bibliography/conferences.bib` has duplicate keys (`Helgeson2024-agu`, `Bhaduri2024-agu`, `Pollack2024-agu`); biber skips the duplicates, so entries are missing from every output.
* `Turek2026-dmdu` and `Hegde2026-dmdu` are identical entries.
* `Pollack2026-dmdu` has a doubled `and` in the author list.
* "Society of Decision Making ..." appears in conference `location` fields; the name is "Society for Decision Making Under Deep Uncertainty".
* The Gourevitch REEP entry has placeholder volume and pages and prints "Liao, Y. (," because of "(Penny)" in the name.
* biber warns "comma(s) at end of name" for some entry (present before any CLAS work).

## Proposed build order

1. Collect examples; answer the open questions; finalize the section list.
2. Work on the `clas-cv` branch (created off `main`; never commit this work to `main` directly). Copy the template into `templates/`.
3. Fix the data issues above, then add the bib fields and YAML keys; check `git diff docs/Pollack-CV.tex` after each batch.
3a. Reorganize `service.yml` by scope (new entries, `scope` key, optional role/activity split) and update the LaTeX service section. This is an intentional change to the professional CV, in its own commit. The other template ideas above follow the same rule, one commit each.
4. Write `generate_clas_cv.py`: load data, normalize authors to "Last, F. M.", fill the top block, then one function per section that clones the template's example table and fills it (handling split runs). Remove sections that do not apply.
5. Add a pixi task (for example `pixi run build-clas`) and write output to `docs/Pollack-CLAS-CV.docx`.
6. Test: open in Word and compare against the template and the colleague examples; check hyperlinks, page-number header, and that the LaTeX CV output is unchanged.
7. Document the workflow in `README.md`.

## Definition of done

* `pixi run build-clas` produces a `.docx` that matches the template's structure closely enough that colleagues' examples and CLAS guidance say it is acceptable.
* Every publication shows its contribution marker; every presentation is in a scope group.
* `docs/Pollack-CV.tex` regenerates identically (or with only intended changes) after the data edits.
* The README explains the yearly update steps.

## Reference

* Template inspected from `~/Downloads/CLAS-Standard-CV-template.docx` (December 2026).
* CLAS template URL given in the guidance: `resource.clas.uiowa.edu/sites/resource.clas.uiowa.edu/files/2024-05/CLAS-Standard-CV-template.docx`.
* CLAS contact named in the guidance: Rachel Spengler.
