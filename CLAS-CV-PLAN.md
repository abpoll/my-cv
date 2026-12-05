# Plan: generate the yearly CLAS Standard CV (.docx) from this repo

**Status:** planning. No generator code exists yet. Development starts when example CVs arrive from colleagues.

## Goal

Produce the University of Iowa CLAS Standard CV, a Word (`.docx`) file required for annual reviews, merit, and promotion, from the same data that already builds the professional LaTeX CV. A new year should mean: update data, run one command, review the `.docx`.

## What CLAS requires (as stated)

* Only the CLAS Standard CV is accepted for promotions, annual reviews, merit raises, and other evaluations (since fall 2021). The old APR (Digital Measures) system was discontinued in 2021.
* New faculty "modify your current CV word document to match" the CLAS template (`CLAS-Standard-CV-template.docx`, 2024-05 version).
* Since fall 2024 the "Ten-Day Enrollment" column is no longer required in the teaching chart. The template's teaching table header still reads "Final Enrollment"; whether that column is still expected is unknown.
* No page limit or other instructions have been found. Nothing is entered into an online system.

The wording ("modify your CV to match") suggests a visual match is the standard, not an identical Word structure. Unconfirmed; the colleague examples should settle it.

## Decisions so far

1. **Output:** a `.docx` that follows the CLAS template's layout. Sections that do not apply (creative works, patents, performances, and so on) are dropped.
2. **Tool:** a Python script (proposed name `generate_clas_cv.py`), not a LaTeX template. LaTeX cannot produce this Word file, and Pandoc cannot reproduce the template's table layout. Use `python-docx`, added through pixi (`pixi add python-docx`), reusing the YAML loading in `generate_cv.py`.
3. **Single source of truth:** extend the existing `data/*.yml` and bibliography rather than keeping a separate data set.
4. **Publications and conferences:** add custom fields directly to the `.bib` entries (see "Data to add"). Tested on a scratch copy: biber raises no new warnings and the LaTeX output is unchanged.
5. **Advising:** do not add per-term entries. The script aggregates the existing entries into the "Student Mentoring Summary".
6. **Protect the LaTeX CV:** only add optional keys or new files the LaTeX template does not read. After any data edit run `pixi run build-cv` and `git diff docs/Pollack-CV.tex`; the diff should show only intended changes. The exception is deliberate improvements to the professional CV (such as grouping service by scope), which get their own commits.

## Open questions (waiting on colleague examples or CLAS)

| Question | Why it matters | Who to ask |
|---|---|---|
| What date range goes in "Report includes [Start] to [End]", and does the body list only that period or the full record? | Determines filtering of every section. | Colleagues; Rachel Spengler (CLAS contact) |
| How closely must the formatting match (real tables vs. visually equivalent)? | Determines how much of the template XML to preserve. | Colleagues; Rachel Spengler |
| Is the "Final Enrollment" column still expected? | Whether to record enrollment in `teaching.yml`. | Colleagues |
| Do people drop non-applicable sections or leave them with "None"? | Output structure. | Colleagues |
| Is the review CV different from their general CV? | Which sections to keep. | Colleagues |
| Does "lead" mean first or corresponding author, or "led the work"? | Consistency of the `contribution` field. | Adam |
| Does the mentoring summary need terms (Fall/Spring) or are years enough? | Advising has years only. | Colleagues |

A draft email to colleagues was written; the same two formatting and window questions can go to Rachel Spengler.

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
| Courses Taught at Iowa / Additional Courses | `teaching.yml` | Present. Add `enrollment` only if still expected. |
| Innovations in Teaching | none | Optional; for example the FAIR analyses module. |
| Student Mentoring Summary | `advising.yml` | Aggregate in the script by year, type, and role (strip the "(with ...)" parenthetical). Add optional `students: N` for the capstone team. `end: present` counts through the review year. |
| Student Mentoring (detail) | `advising.yml` | Template wants month and year; data has years only. Add optional start/end months, or print years. |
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
