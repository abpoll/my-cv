# Data reference

This page lists every field in every data file, which CV reads it, and which values are allowed. The [README](../README.md) explains the workflow. Use this page when you are adding a record and want to know what to put in it.

**Which CV reads it.** *Both* means the public LaTeX CV and the CLAS CV use the field. *CLAS only* means the LaTeX CV ignores it, so adding it never changes the public CV.

**Conventions**

* All values are read as text. Quote any value that contains a colon, and write LaTeX escapes (`\&`, `\$`, `--`) freely: the CLAS CV cleans them for Word.
* Years are four digits. `end: present` means ongoing.
* `hide_from: clas` or `hide_from: latex` on any `.yml` entry keeps it off that CV.
* Comments (`#`) in `.yml` files and `%` lines in `.bib` files are ignored by both generators.

## Contents

* [`data/appointments.yml`, `education.yml`, `interests.yml`](#appointments-education-interests)
* [`data/awards.yml`](#awardsyml)
* [`data/grants.yml`](#grantsyml)
* [`data/teaching.yml`](#teachingyml)
* [`data/advising.yml`](#advisingyml)
* [`data/talks.yml`](#talksyml)
* [`data/service.yml`](#serviceyml)
* [`data/reviews.yml` and `peerreview.yml`](#reviewsyml-and-peerreviewyml)
* [`data/media.yml`](#mediayml)
* [`data/software.yml`](#softwareyml)
* [`data/memberships.yml`](#membershipsyml)
* [`bibliography/my-papers.bib`](#my-papersbib)
* [`bibliography/conferences.bib`](#conferencesbib)
* [`_config.yml` and `_config.local.yml`](#_configyml-and-_configlocalyml)

## appointments, education, interests

Used by both CVs. Appointments and education are grouped by institution:

```yaml
University of Iowa:
  - role: Assistant Professor
    org: School of Earth, Environment, and Sustainability
    start: 2026
    end: present
    notes:
      - "adviser: Klaus Keller"      # optional
```

Education lists `degrees:` (each with `degree`, `subject`, `year`) and `notes:` per institution. Interests is a plain list of `- name: ...`.

## awards.yml

*Both.*

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Name of the award. |
| `org` | yes | Who gave it. |
| `year` | yes | Year received. |
| `link` | no | URL. |
| `award` | no | Amount or description. The CLAS CV prints it in parentheses after the title, unless you already wrote the parentheses. |

The CLAS CV merges awards with the same `title`, `org`, and `award` into one year range (for example "2024–2026").

## grants.yml

*Both*, except where noted.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Project title. |
| `funder` | yes | Sponsor. |
| `start`, `end` | yes | Years. |
| `amount` | yes | Total amount. The CLAS CV prints a yellow TODO if it is missing. |
| `role` | when you are not PI | For example "Co-Principal Investigator". |
| `PI` | when you are not PI | Leave it out when you are the PI: the CLAS CV then names no PI, and drops the Personnel column in a group where nobody else needs naming. |
| `number` | no | Award or contract number. CLAS only. Prints after the funder as `#number`. |
| `ui_amount` | no | The University of Iowa share. CLAS only. |
| `status` | no | `funded` (default), `pending` (prints under "In Review / Pending"), or `unfunded` (prints under "Not Funded"). Pending and unfunded proposals are left off the LaTeX CV. |
| `internal` | no | `true` for internal awards. The CLAS CV prints them under "Funded - Internal". |
| `personnel` | no | Free text, separate people with `;`. CLAS only. |
| `award` | no | Program name for an internal award (for example `ICRU`). CLAS only. Prints in parentheses after the funder. |
| `student` | no | Student named on an undergraduate research award. CLAS only. Prints as "Student: ...". |
| `hide_from` | no | For example `latex`, for undergraduate research awards that belong on the CLAS CV only. |

Undergraduate research awards (such as ICRU) go here as an internal grant, not in `advising.yml`.

## teaching.yml

*Both*, except where noted.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Course title. |
| `course` | yes | Course code, printed exactly as you write it (for example `SEES: 4770`). |
| `university` | yes | Institution. |
| `semester`, `year` | yes | `Spring`, `Summer`, `Fall`, or `Winter`; four-digit year. |
| `role` | no | For example `Primary Instructor`. The CLAS CV does not print it. |
| `enrollment` | Iowa courses | Number of students. CLAS only. A missing value on an Iowa course prints a yellow TODO. |
| `kind` | no | Leave out for courses you taught. `ta` for teaching assistantships and fellowships, `guest` for guest lectures. CLAS only. These print in their own subsections when `INCLUDE_TA_AND_GUEST_TEACHING` is `True` in `generate_clas_cv.py` (it is `False` now). |

## advising.yml

*Both*, except where noted. This file lists people you advise or serve with.

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | The person. |
| `type` | yes | See below. |
| `university` | yes | Where they study; the CLAS CV groups rows by institution. |
| `start`, `end` | yes | Years. |
| `field` | no | Department or area. |
| `role` | no | For example "Research Co-Mentor (with Klaus Keller)". |
| `degree` | graduate rows | For example `Ph.D.`. Committee rows print the degree only. |

`type` decides where the person appears in the CLAS CV:

| `type` | Section |
|---|---|
| `Postdoctoral`, `Graduate`, `Undergraduate` | Student Mentoring (advisees). |
| `Graduate Committee` | Graduate Committee Membership. Set `role: Member`. |
| `Independent Study` | Independent Study Instruction. |

Adding a new type also requires an entry in `filters.py` (`sort_advisees`), or the public CV build fails with a `KeyError`.

## talks.yml

*Both*, except where noted.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Talk title. |
| `event` | yes | Meeting, seminar, or colloquium. |
| `org` | yes | Host organization. |
| `location` | yes | City, state, or `Remote`. |
| `month`, `year` | yes | Full month name; four-digit year. |
| `scope` | CLAS only | `international`, `national`, `regional`, `state`, `university`, `department`, or `local`. Describes the reach of the audience. A missing value prints a yellow TODO. |
| `type` | CLAS only | For example `Invited Talk`. Combined with `scope` into headings such as "National - Invited Talk". |
| `link` | no | URL (a recording or slides). If set, the title is a hyperlink. |

## service.yml

*Both*, except where noted.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | What you did. |
| `org` | no | Organization. Department-level entries default to the school. |
| `role` | no | For example `Member`. |
| `start`, `end` | no | Years. |
| `scope` | CLAS only | `profession`, `policy`, `department`, `college`, `university`, or `community`. |
| `category` | profession only | Subheading under Profession: `Grant and Proposal Review`, `Conference and Session Organization`, or `Community of Practice Service`. Manuscript Review is built from `reviews.yml`, so it needs no entries here. |
| `hide_from` | no | For example `clas`, for training records. |

## reviews.yml and peerreview.yml

`reviews.yml` is *CLAS only* and holds manuscript reviews per year. List the journal once per manuscript:

```yaml
2026:
  - Water Resources Research
  - Water Resources Research      # prints "Water Resources Research (2)"
  - Earth's Future
undated:                          # journals you know you reviewed for but have not yet assigned to a year
  - Nature Communications
```

An `undated:` journal prints with a yellow `[TODO: years]`. Move it into a year as you reconstruct it. `peerreview.yml` is the older flat list of journals that the LaTeX CV still reads. The CLAS build warns about any journal that is in `peerreview.yml` but in no year of `reviews.yml`.

## media.yml

*Both*, except where noted.

| Field | Required | Meaning |
|---|---|---|
| `title`, `author`, `publication`, `date`, `url` | yes | The item. |
| `annotation` | no | One or two short sentences (CLAS asks for 50 words or fewer) saying what it was: an interview, a quote, coverage of your paper. CLAS only. Nothing prints when it is empty. |

## software.yml

*CLAS only.* Software and data you made or maintain that are **not** tied to one paper. Archives for a paper come from its `repo` field in `my-papers.bib` instead.

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Name and short description. |
| `type` | yes | `Software` or `Dataset` (the CV prints "Data"). |
| `contribution` | yes | Same values as the papers: `lead`, `senior`, `secondary`, `equal`, `minor`. |
| `url` | yes | Repository or archive. |
| `description` | no | One sentence. |
| `published` | no | Year. If you leave it out, `start`/`end` are used. |
| `maintenance` | no | For example `active`. |
| `annotation` | no | For example usage counts. |

## memberships.yml

*CLAS only.* Professional society memberships. The section is omitted until you add an entry.

```yaml
- name: American Geophysical Union
  start: 2019
  end: present
```

## my-papers.bib

Standard BibTeX or biblatex entries, with these extra fields (the LaTeX CV ignores them). The same notes are at the top of the file.

| Field | Meaning |
|---|---|
| `contribution` | One value per entry, describing **your** contribution: `lead` (you led the work, prints `*`), `senior` (you supervised or directed it, `*`), `secondary` (`**`), `equal` (`***`), `minor` (`****`). A missing value prints a yellow `[TODO: *]`. |
| `advisedgrad`, `advisedpostdoc`, `advisedundergrad` | `{Last, First and Last, First}`. People on the author list whom you advised. The CV underlines them and prints a legend. A surname plus first initial is enough to match: `{Sarazen, Elaine}` underlines "Sarazen, E.". |
| `repo` | URL of a code or data archive. It prints under Software and Data as "Code and data archive for: title". |

Entry types decide the section: `@article` is Refereed Articles, `@unpublished` is Preprints and Manuscripts Under Review, and `@techreport` or `@misc` is Technical Reports and Public Comments. All three groups are numbered from newest down, with the contribution mark before the author list.

## conferences.bib

Standard `@inproceedings` entries, with:

| Field | Meaning |
|---|---|
| `keywords` | `presentation` (oral), `poster`, or `panel`. |
| `scope` | `international`, `national`, `regional`, `state`, `university`, `department`, or `local`. This is the reach of the meeting series, not where it happened: an AGU meeting held in the US is still international. |
| `advised*` | Same as above. |

The CLAS CV groups entries as "International - Oral", "National - Poster", and so on.

## _config.yml and _config.local.yml

`_config.yml` holds `person:` (name, title, department, email, address, and links), `paths:` (where the `.bib` and `.yml` files live), and the `publications:` and `sections:` lists that tell the **LaTeX** generator which files to read and in what order. The CLAS generator reads `person:` and `paths:` from it, but it picks its own files by name, so adding a file to `sections:` affects only the LaTeX CV.

`_config.local.yml` is git-ignored. Anything under `person:` there overrides `_config.yml`. I use it for the phone number.
