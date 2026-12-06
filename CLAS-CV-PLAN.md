# Plan: generate the yearly CLAS Standard CV (.docx) from this repo

**Status:** first draft generator built (`generate_clas_cv.py`, `pixi run build-clas`). The data fields still needed are listed in `build-docs/CLAS-DATA-GUIDE.md` (local working document, not tracked in git); the generator highlights each gap as a yellow `[TODO]` in the document.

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
2. **Tool: `python-docx`** (a Python script, proposed `generate_clas_cv.py`, run as a pixi task). It opens the CLAS template as a style base (page setup, styles, header with page number), clears the body, and writes the content with the template's styles. Chosen because the Word file is the priority, Python is already needed to read the data, and writing the `.docx` directly gives the most control with the fewest moving parts. Quarto and Typst were considered and deferred (see "Later options"). The professional LaTeX CV stays as is.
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

## Direction: `python-docx` now; other tools later

Decision (December 2026): the priority is the Word CV for the annual review, so use the simplest path that gives control over the output.

**Approach:**
* Open the CLAS template with `python-docx`, keep its page setup, styles (`heading`, `section2`, `section3`), margins, and page-number header, remove the body, and write the content with those styles. This avoids the template's placeholder text and split runs.
* Use tables for entries (date | details), teaching, and grants, as in the colleague example; the exact template table XML does not need to be cloned.
* Filter content with the data flags (`scope`, `hide_from`) so a public or shortened Word variant is possible from the same script.

**First milestone:** a first draft `docs/Pollack-CLAS-CV.docx` built from the data that already exists, with clearly marked gaps for missing fields (enrollment, contribution markers, months and status for advising, and so on). Review it in Word, then fill gaps section by section.

**Timeline (deadline in a little over a month; confirm the exact date):**
* Week 1: first draft from existing data; start filling data fields.
* Weeks 2-3: finish data fields; complete all sections.
* Week 4: review in Word, compare against the colleague example, fix.
* Last week: buffer. Fallback is to finish small items by hand in Word.

## Later options (after the deadline)

* **Quarto** could give one source for Word, HTML (for abpoll.github.io), and PDF, and a Quarto-native public profile. Its Word output goes through Pandoc with a reference `.docx`, which gives less control than writing the file with `python-docx`. The YAML and bib data work done now is tool-independent and would carry over.
* **Typst** (a PDF engine, also available inside Quarto) would replace XeLaTeX and biber. It does not affect the Word output and does not improve the current working LaTeX CV enough to prioritize.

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

## Known data issues

Fixed since the first version of this plan: the duplicate conference keys, the doubled `and` in `Pollack2026-dmdu`, and the duplicate Turek/Hegde entry.

Still open (in the bibliography repo):

* "Society of Decision Making ..." (should be "Society for Decision Making ...") remains in two conference `location` fields (`conferences.bib`, the Denver and Delft entries).
* The Gourevitch REEP entry has placeholder volume and pages (the generator skips them) and a name with a parenthetical, "(Penny)".
* biber warns "comma(s) at end of name" for some entry.

## Build order and progress

1. Done: collect the first colleague example; decide on `python-docx`; copy the template into `templates/` (`CLAS-Standard-CV-template.docx`).
2. Done: first-draft generator `generate_clas_cv.py` with a pixi task (`build-clas`) and a `clas:` block in `_config.yml`. It rebuilds the template's look (styles, table widths, page-number header), highlights missing data, and supports the fields in the data guide (months, grant groups and award numbers, scope grouping, service categories, per-year reviews). The LaTeX template ignores pending grants, so they cannot leak onto the professional CV.
3. Next (you): add the data fields in `build-docs/CLAS-DATA-GUIDE.md` (local working document, not tracked in git); rebuild after each batch and watch the `[TODO]` count drop. After any data edit check `git diff docs/Pollack-CV.tex`.
4. Next: review the Word file in Word (page breaks, table widths, fonts); fix layout issues in the generator.
5. Reorganize `service.yml` by scope and update the LaTeX service section (an intentional change to the professional CV, its own commit). Other template ideas listed below follow the same rule.
6. Optional: student/postdoc author underlines, software and dataset entries, media annotations, and a LaTeX template change that builds the peer-review list from `reviews.yml`.
7. Document the yearly workflow in `README.md` (pending).

## Definition of done

* `pixi run build-clas` produces a `.docx` that matches the template's structure closely enough that colleagues' examples and CLAS guidance say it is acceptable.
* Every publication shows its contribution marker; every presentation is in a scope group.
* `docs/Pollack-CV.tex` regenerates identically (or with only intended changes) after the data edits.
* The README explains the yearly update steps.

## Reference

* Template inspected from `~/Downloads/CLAS-Standard-CV-template.docx` (December 2026).
* CLAS template URL given in the guidance: `resource.clas.uiowa.edu/sites/resource.clas.uiowa.edu/files/2024-05/CLAS-Standard-CV-template.docx`.
* CLAS contact named in the guidance: Rachel Spengler.
