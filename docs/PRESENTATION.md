# Vehicle Maintenance Management System
## IT301 Final Project Presentation — Slide Deck & Speaker Notes

> **Total Target Duration:** **9 Minutes** *(comfortably inside Deliverable 3's **8–10 minute** recommendation)*  
> **Alternative 4-Minute Slide Version *(if instructor follows §14's 14-min total session)*:** Focus on **Slides 1, 3, 4, 6, 7, 11, and 12** (~35 sec each), skip detail-reading on Slides 2/5/8/9/10, and transition directly into the **5-minute Live Demo**.

### Time Allocation & Team Split Overview

| Slide | Title | Target Time | Suggested Presenter (3-Student Team) |
|---|---|---|---|
| 1 | Title Slide — Vehicle Maintenance Management System | 0:30 | Member 1 |
| 2 | Project Introduction & Target Users | 0:45 | Member 1 |
| 3 | Problem Overview | 0:45 | Member 1 |
| 4 | Proposed Solution & Key Objectives | 0:45 | Member 1 |
| 5 | System Features (8 Live Modules) | 1:00 | Member 2 |
| 6 | Technologies Used & Python Concept Coverage | 0:45 | Member 2 |
| 7 | System Architecture (4-Layer OOP Design) | 1:00 | Member 2 |
| 8 | Database Design (SQLite Schema v1.0) | 1:00 | Member 3 |
| 9 | Application Screenshots — Core Workflows | 0:50 | Member 3 |
| 10 | Application Screenshots — Analytics & Reports | 0:40 | Member 3 |
| 11 | Testing Results & Quality Assurance | 0:50 | Member 3 |
| 12 | Limitations, Future Work & Conclusion | 0:40 | Member 1 *(wrap-up)* |
| **Total** | **12 Slides** | **~9:30** | *(Balanced ~3 min per member)* |

*(For a **2-student team**: Member A presents Slides 1–4 & 12; Member B presents Slides 5–11.)*

---

## Slide 1 — Title Slide
**Vehicle Maintenance Management System**  
*A Desktop Software Solution for Preventive Vehicle Upkeep & Service Tracking*

- **Course:** IT301 – Advanced Programming Tools *(Academic Year 2026–2027)*
- **Department:** Software Engineering — Third Year
- **Instructor:** Dr. Ahmed Ali Mohammed Warad
- **Team Members:** `[Member 1 — ID]` | `[Member 2 — ID]` | `[Member 3 — ID]`
- **Tech Stack:** Python 3.14 • CustomTkinter 6.0 • SQLite 3.50

> **Speaker Notes (~30s):** Greet the instructor and audience. State the project title, team members, and one-sentence summary: a standalone Python desktop app replacing manual vehicle maintenance logs with structured scheduling, history, expense tracking, and reporting.

---

## Slide 2 — Project Introduction & Target Users
**Why Structured Vehicle Maintenance Matters**

- Vehicles need recurring **time-based** and **mileage-based** upkeep to stay safe and reliable.
- Most owners and small operators still rely on **paper booklets, loose receipts, or spreadsheets**.
- **Target Users:**
  - Individual / household vehicle owners
  - Small business fleet coordinators (delivery vans, rentals, service cars)
  - Small independent repair shops / institutional transport officers
- **Operational Context:** Single-workstation, offline-ready desktop application—zero server setup required.

> **Speaker Notes (~45s):** Explain briefly that preventive upkeep depends on whichever arrives first—elapsed days or distance driven—and introduce who actually benefits from this tool on a day-to-day basis.

---

## Slide 3 — Problem Overview
**The Four Core Problems With Manual Tracking**

1. **Missed or Delayed Maintenance** — Forgetting oil changes, brake checks, or inspections increases breakdown risk and repair bills.
2. **Fragmented Service Records** — Lost paper invoices make it hard to verify past repairs, warranty work, or recurring faults.
3. **Poor Cost Visibility** — No simple way to track total spend per vehicle, top expense categories, or monthly trends.
4. **Data Entry Errors & Inconsistencies** — Duplicates, bad dates, malformed plates, and contradictory odometer readings erode record reliability.

> **Speaker Notes (~45s):** Keep this punchy—one sentence per pain point. Emphasize that these problems motivated real engineering decisions (dynamic alerts, relational integrity, single-source-of-truth costs, and multi-layer validation).

---

## Slide 4 — Proposed Solution & Key Objectives
**From Static Notes to Proactive Maintenance Management**

- **Centralized Desktop System** built with **Python**, **CustomTkinter**, and **SQLite**.
- **Six Measurable Objectives Achieved:**
  - Full **CRUD + Search** across 5 normalized SQLite tables
  - **Dynamic urgency tracking** (*Overdue*, *Due Soon*, *Up to Date*)
  - **Defense-in-depth validation** & atomic transactions (zero crashes on invalid inputs)
  - **Expense summaries & CSV/TXT exports**
  - **Modern 8-screen GUI** meeting all 7 IT301 GUI requirements
  - **Modular 4-layer OOP code** verified by **31 automated tests**

> **Speaker Notes (~45s):** Frame the shift from *reactive breakdown repairs* to *proactive preventive maintenance*. Mention that every objective is measurable and verified in the finished app.

---

## Slide 5 — System Features
**Eight Integrated Functional Modules *(Exceeds 5+ Minimum)***

| Module | Key Capabilities |
|---|---|
| **1. Dashboard** | Live KPI cards, prioritized Overdue/Due Soon alerts, recent activity, quick actions |
| **2. Vehicles** | Full CRUD, plate/VIN normalization, lifecycle status, quick odometer update, history jump |
| **3. Maintenance Records** | Full CRUD, multi-filter search, duplicate guard, atomic odometer bump & auto-renewal |
| **4. Maintenance Scheduling** | Date/odometer triggers, urgency color tags, `while`-loop milestone projection, *Mark Completed* |
| **5. Service History** | Chronological per-vehicle timeline, summary strip, set-based category coverage, details panel |
| **6. Expenses** | Live total/avg/max KPIs, visual category progress bars, vehicle & `YYYY-MM` tables |
| **7. Reports** | Maintenance & Expense report generator, monospace preview, **UTF-8 CSV / TXT export** |
| **8. Settings & Lookups** | Persisted JSON preferences (currency, unit, thresholds, Light/Dark) + Categories & Providers CRUD |

> **Speaker Notes (~60s):** Highlight the connected workflow rather than reading every word: *add a vehicle → schedule recurring oil change → mark completed → odometer updates automatically → next occurrence is scheduled → Dashboard, History, Expenses, and Reports update live.*

---

## Slide 6 — Technologies Used
**Practical Stack & Meaningful IT301 Python Coverage**

- **Core Runtime:** `Python 3.14.7`
- **GUI Framework:** `CustomTkinter 6.0.0` *(+ `darkdetect 0.8.0`, `packaging 26.4`)*
- **Database:** `SQLite 3.50.4` *(embedded via standard-library `sqlite3`)*
- **Stdlib Modules:** `tkinter`, `datetime`, `json`, `csv`, `pathlib`, `logging`, `unittest`, `dataclasses`, `math`, `re`
- **All 10 IT301 Python Concepts Applied Meaningfully:**
  - **OOP** (dataclasses, repos, services, views, custom exceptions) • **`try/except`** & atomic rollbacks
  - **Lists, Tuples, Sets, Dicts** (alerts, immutable rules, category coverage diffs, aggregations)
  - **`for` & `while` loops** (recurring milestone projection & safe non-conflicting export filenames)
  - **String methods, indexing & slicing** (plate normalization, `YYYY-MM` slicing, preview truncation)
  - **File read/write** (`settings.json`, CSV/TXT exports, `app.log`)

> **Speaker Notes (~45s):** Emphasize *why* SQLite + CustomTkinter were chosen (zero external server setup, portable local file, modern Light/Dark desktop UX) and call out one concrete example each for `while` loop, `set`, and string slicing—instructors love asking about these!

---

## Slide 7 — System Architecture
**Strict 4-Layer OOP Design *(GUI Never Touches SQL Directly)***

```mermaid
flowchart LR
    GUI["Presentation Layer<br/>gui/ (CustomTkinter)<br/>App Shell, 8 Views, 4 Components"]
    SVC["Business Logic Layer<br/>services/ (6 OOP Services)<br/>Rules, Urgency, Transactions, Reports"]
    REPO["Data Access Layer<br/>database/ (DatabaseManager + 5 Repos)<br/>Parameterized SQL & Error Translation"]
    DB[("Local Storage<br/>SQLite DB (5 Tables)<br/>settings.json • app.log • CSV/TXT")]

    GUI --> SVC --> REPO --> DB
```

- **Downward-Only Dependencies:** Verified statically via AST test (`gui/` has **zero** imports of `sqlite3` or `database.*`).
- **Defense-in-Depth Validation:** GUI checks → Service/Validator rules → SQLite `CHECK`/`UNIQUE`/`FK` constraints.
- **Atomic Transactions:** Logging a service, bumping odometer, completing a schedule, and renewing recurrence commit together or roll back cleanly.
- **Codebase Scale:** `52` Python files (`8,437` lines: `7,117` source + `1,320` tests).

> **Speaker Notes (~60s):** Walk left-to-right across the 4 layers. Explain the concrete payoff: business logic is testable without opening a window, every database error turns into a friendly message, and team members could develop modules in parallel cleanly.

---

## Slide 8 — Database Design
**Normalized 3NF SQLite Schema v1.0 *(5 Tables • 6 Indexes)***

```mermaid
erDiagram
    VEHICLES ||--o{ MAINTENANCE_SCHEDULES : "has"
    VEHICLES ||--o{ MAINTENANCE_RECORDS : "history"
    SERVICE_CATEGORIES ||--o{ MAINTENANCE_SCHEDULES : "classifies"
    SERVICE_CATEGORIES ||--o{ MAINTENANCE_RECORDS : "classifies"
    SERVICE_PROVIDERS |o--o{ MAINTENANCE_SCHEDULES : "preferred"
    SERVICE_PROVIDERS |o--o{ MAINTENANCE_RECORDS : "performs"
    MAINTENANCE_SCHEDULES |o--o| MAINTENANCE_RECORDS : "fulfilled by (UNIQUE)"
```

- **Single Source of Truth:** Costs live on `maintenance_records` (no redundant `expenses` or `service_history` tables).
- **Dynamic Urgency:** Only durable workflow states (`Pending`/`Completed`/`Cancelled`) are stored; *Overdue*/*Due Soon* are computed live.
- **Strict Referential Integrity (`PRAGMA foreign_keys = ON`):**
  - `ON DELETE RESTRICT` protects vehicles with history and active categories.
  - `ON DELETE CASCADE` cleans schedules for unused vehicles; `SET NULL` preserves records if a provider or schedule is removed.
- **Reproducible Setup:** Auto-initialized on first run + mirrored identically in standalone `database/schema.sql`.

> **Speaker Notes (~60s):** Highlight the two smartest schema choices: (1) why there's no separate `expenses` table, and (2) why `ON DELETE RESTRICT` blocks deleting a vehicle that already has service logs—which you will also show during the live demo!

---

## Slide 9 — Application Screenshots: Core Workflows
**Clean, Organized Desktop Interface *(Insert Live Captures)***

| Left Visual | Right Visual |
|---|---|
| **`[Insert Live Screenshot: Dashboard]`**<br/>*KPI cards, Overdue/Due Soon alerts & Recent Activity* | **`[Insert Live Screenshot: Vehicles]`**<br/>*Search, status filter & Add/Edit Vehicle modal* |
| **`[Insert Live Screenshot: Scheduling]`**<br/>*Color-coded urgency tags & Milestone projection* | **`[Insert Live Screenshot: Maintenance Records]`**<br/>*Multi-criteria filters & Log Service modal* |

> **Speaker Notes (~50s):** Point briefly to visual consistency (dark sidebar, live overdue badge, semantic status colors paired with text labels, Light/Dark mode toggle). *Do not describe uncaptured screens—capture these 4 directly from `python main.py` before presenting.*

---

## Slide 10 — Application Screenshots: Analytics & Validation
**History, Expense Insights, Reports & Error Handling *(Insert Live Captures)***

| Left Visual | Right Visual |
|---|---|
| **`[Insert Live Screenshot: Service History]`**<br/>*Chronological timeline, coverage sets & detail inspector* | **`[Insert Live Screenshot: Expenses]`**<br/>*Category progress bars, vehicle & monthly breakdowns* |
| **`[Insert Live Screenshot: Reports]`**<br/>*Generated Expense/Maintenance preview & CSV/TXT export* | **`[Insert Live Screenshot: Validation / Guard]`**<br/>*Friendly error blocking invalid input or restricted delete* |

> **Speaker Notes (~40s):** Briefly highlight how raw service logs turn into clear spending breakdowns and exportable reports, and confirm that invalid actions show helpful dialogs instead of crashing.

---

## Slide 11 — Testing Results & Quality Assurance
**Automated Verification Across All 13 QA Areas**

- **Syntax Check (`compileall`):** Exit code `0` across all packages.
- **DB Health Check (`main.py --check-db`):** `Foreign keys active: True` • 5 tables • 6 indexes • 10 seeded categories.
- **Automated Test Suite (`unittest`):** **`31 / 31` Passed in `4.597s`**
  - Database & `schema.sql` parity (`7` tests)
  - Validators, string & date edge cases (`7` tests)
  - Repositories, SQL injection & FK policies (`4` tests)
  - Services, `while` projection, atomic renewal & exports (`5` tests)
  - End-to-end 14-step GUI flow (`1` test) & QA regression/AST/button audit (`7` tests)
- **Real Bugs Caught & Fixed:** Rejected `nan`/`inf`, punctuation-only plates (`"---"`), and `bool`-as-`int`; hardened `settings.json` startup validation; fixed stale report preview sync; removed direct `ExpensesView → repo` coupling.

> **Speaker Notes (~50s):** Mention that testing actually found and fixed real edge-case bugs (like `float("nan")` slipping past `< 0`!). Be transparent that final interactive visual review and native Save-dialog testing on Windows complete QA before submission.

---

## Slide 12 — Limitations, Future Work & Conclusion
**Summary & Next Steps**

- **Current Limitations (Honest Scope):**
  - Single-user local SQLite desktop app (in-app alerts only; no SMS/email or network sync).
  - Canonical internal distance unit (`km`/`mi` toggle updates labels without converting past integers).
  - CSV/TXT exports only (no styled PDF invoices or embedded `matplotlib` charts yet).
- **Future Extensions:** Embedded charts • PDF invoice export • Auto unit conversion • Per-vehicle maintenance budgets • Backup/restore snapshots.
- **Conclusion:** Delivers a **complete, modular, thoroughly tested** Python desktop system satisfying all IT301 technical, database, GUI, and OOP requirements—ready for live demonstration!

**Thank You — Questions & Live Demonstration Next**

> **Speaker Notes (~40s):** State two honest limitations, one exciting extension, and one crisp closing sentence handing straight into the 5-minute live demonstration (launch, add vehicle, search, update, delete guard, log service, display report, validate bad input).

---

## Pre-Presentation Checklist (Do Before Standing Up)
- [ ] Replace `[Member Name — ID]` on Slide 1 and `[Insert Live Screenshot]` placeholders on Slides 9–10 using genuine captures from `python main.py`.
- [ ] Pre-seed 2–3 realistic vehicles, 1 overdue schedule, 1 recurring schedule, and 4–5 service logs in `data/maintenance.db` (or test launching clean) so screenshots and the live demo shine immediately.
- [ ] Confirm with Dr. Ahmed Ali Mohammed Warad whether your slot gives **8–10 min for slides** or **4 min slides + 5 min live demo + 5 min Q&A** (§14).
- [ ] Rehearse transitions once with a stopwatch so every team member stays comfortable explaining *any* layer during Q&A.
