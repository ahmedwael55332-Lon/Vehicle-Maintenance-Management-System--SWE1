# Vehicle Maintenance Management System
## Technical Report — IT301: Advanced Programming Tools

---

## 1. Cover Page

| Field | Details |
|---|---|
| **Course** | IT301 – Advanced Programming Tools |
| **Department** | Software Engineering |
| **Academic Level** | Third Year |
| **Academic Year** | 2026–2027 |
| **Project Title** | **Vehicle Maintenance Management System** |
| **Application Type** | Standalone Desktop Application (`Python`, `CustomTkinter`, `SQLite`) |
| **Course Instructor** | Dr. Ahmed Ali Mohammed Warad |
| **Proposed Project Weight** | 30 Marks |
| **Submission Date** | `[Insert Submission Date]` |

### Group Members & Assigned Responsibilities

| # | Full Name | Student ID | Primary Responsibilities |
|---|---|---|---|
| 1 | `[Member 1 Full Name]` | `[Student ID]` | `[e.g., Database Layer, Models & Schema Tests]` |
| 2 | `[Member 2 Full Name]` | `[Student ID]` | `[e.g., Business Logic Services, Utilities & Service Tests]` |
| 3 | `[Member 3 Full Name — Optional]` | `[Student ID]` | `[e.g., CustomTkinter GUI, Integration, Documentation & QA]` |

> **Academic Integrity Notice:** All group members must be able to explain and modify any component of the submitted system during the final oral defense. Update the acknowledgments and AI-assistance disclosure in Section 13 and `README.md` before final submission.

*(Recommended Export Formatting: Insert page breaks between major sections, export to PDF at 11pt body font with 1-inch margins; total length naturally spans **12–15 pages** once live GUI screenshots are inserted.)*

---

## 2. Introduction

### 2.1 Project Background

Vehicles—whether owned privately by households or operated in modest commercial or institutional fleets—require consistent preventive and corrective maintenance to remain safe, dependable, and economical. Routine services such as oil and filter changes, brake inspections, tire rotations, battery checks, and periodic multi-point inspections follow recurring schedules governed by elapsed time, distance traveled (odometer reading), or whichever limit arrives first.

Despite the operational and financial importance of timely upkeep, many vehicle owners and small fleet coordinators rely on paper service booklets, scattered repair receipts, standalone spreadsheets, or informal memory. As the number of vehicles and historical interventions increases, manual tracking methods become fragmented, inconsistent, and difficult to query. Critical deadlines are overlooked, prior warranty work becomes hard to confirm, and long-term maintenance costs remain obscured.

The **Vehicle Maintenance Management System** addresses this everyday gap through a dedicated, offline-capable desktop software application developed using **Python 3.14**, **CustomTkinter 6.0**, and **SQLite 3.50**. Rather than serving as a basic exercise or static record sheet, the application applies third-year software engineering principles—layered Object-Oriented Programming (OOP), normalized relational persistence, parameterized SQL, multi-layer validation, automated urgency evaluation, and exportable reporting—to deliver a practical, reliable tool.

### 2.2 Document Purpose and Scope

This technical report documents the analysis, architectural design, relational database design, implementation details, automated verification results, known limitations, and future direction of the completed **Vehicle Maintenance Management System** prepared for **IT301 – Advanced Programming Tools**. All claims, code metrics, database definitions, and test results reported herein reflect the actual implemented repository and executed verification runs; no unimplemented features or fabricated screenshots are included.

### 2.3 Target Users

- **Primary Users:**
  - **Small Business Fleet Coordinators / Supervisors** overseeing modest groups of operational vehicles (e.g., delivery vans, service sedans, or rental vehicles) who require rapid status visibility, overdue maintenance alerts, and cost breakdowns.
  - **Individual / Household Vehicle Owners** managing one or more personal vehicles who want organized service histories, predictable maintenance reminders, and clear expense tracking.
- **Secondary Users:**
  - **Small Independent Auto Repair Shops / Institutional Transport Officers** maintaining service logs on a single local workstation and generating readable maintenance summaries.

Users are assumed to have basic desktop computer literacy and require no programming or database knowledge to operate the software.

### 2.4 Report Overview

Sections 3–6 define the problem, measurable objectives, functional requirements, and non-functional requirements. Sections 7–8 present the layered system architecture, Use Case diagram, frozen v1.0 SQLite database schema, and Entity Relationship diagram. Section 9 details the implementation across every package and maps all ten required IT301 Python concepts to exact source locations. Section 10 presents the executed automated testing suite (31 tests) and code-review fixes. Sections 11–13 document challenges, honest limitations, conclusions, future work, and references.

---

## 3. Problem Statement

Individual vehicle owners and small fleet operators lack a centralized, reliable, and easy-to-use desktop system to store vehicle profiles, track recurring preventive maintenance schedules, and preserve verifiable service histories. In practice, manual record-keeping produces four recurring problems:

1. **Missed or Delayed Maintenance:** Relying on memory or static notes leads to overdue oil changes, brake replacements, and safety inspections—raising the risk of mechanical breakdowns, safety hazards, and costly emergency repairs.
2. **Fragmented Service Records:** Paper invoices, receipts, and ad-hoc spreadsheets are easily misplaced or inconsistently labeled, making it difficult to verify what work was performed, which workshop executed it, or whether a repair remains under warranty.
3. **Poor Cost Visibility:** Without structured, queryable expense logs, owners cannot accurately compute total spending per vehicle, compare service categories, monitor monthly spending trends, or budget for upcoming upkeep.
4. **Data Entry Errors and Inconsistencies:** Unvalidated manual logs allow duplicate vehicle identifiers, formatting discrepancies (e.g., inconsistent license plate casing), negative or malformed numeric entries, impossible calendar dates, and contradictory odometer histories that undermine resale documentation and audit trust.

### Proposed Solution Summary

The implemented solution is a standalone desktop application that centralizes all five core domain entities (**vehicles**, **service categories**, **service providers**, **maintenance schedules**, and **maintenance records**) inside a normalized local **SQLite** database, exposes every workflow through an organized **CustomTkinter** graphical interface with live **Dashboard** alerts, enforces strict **multi-layer validation**, and generates **on-screen and exportable (CSV/TXT) reports**.

---

## 4. Project Objectives

To satisfy IT301 guidelines (minimum of four measurable objectives), six concrete, measurable objectives guided development:

| # | Objective Statement | Target Problem | How Measured / Verified | Status |
|---|---|---|---|---|
| **O1** | Centralize vehicle profiles, preventive schedules, and completed service logs inside a normalized SQLite database supporting 100% of required CRUD and search operations. | Fragmented, easily lost service records. | All CRUD, search, and persistence tests pass across 5 tables with `PRAGMA foreign_keys = ON`. | **Achieved** |
| **O2** | Automate rule-based preventive maintenance evaluation against current dates and odometer readings to classify every pending task as *Overdue*, *Due Soon*, or *Up to Date*, surfacing alerts on the Dashboard. | Missed or delayed maintenance. | Verified via time-only, mileage-only, dual-trigger, boundary, and sorting tests plus `while`-loop milestone projection. | **Achieved** |
| **O3** | Enforce multi-layer validation, exception handling, and parameterized SQL queries so that tested invalid inputs and inconsistent operations are rejected cleanly without application crashes. | Data entry errors, duplicates, SQL risk, and crashes. | Negative tests covering blank text, `"---"`, `nan`/`inf`, booleans, impossible dates, duplicate plates, rollback, and SQL injection payloads pass. | **Achieved** |
| **O4** | Deliver maintenance and expense summary reporting (by vehicle, category, and `YYYY-MM` period) with UTF-8 export to external CSV and TXT files. | Poor spending visibility and external record sharing. | Verified report totals match exact sums, empty-data states render cleanly, and CSV/TXT exports write/read reliably. | **Achieved** |
| **O5** | Build an intuitive CustomTkinter desktop interface implementing all 7 mandatory IT301 GUI components (main screen, forms, navigation, search, data display, validation, error/success messages). | Usability barriers of manual tools. | All 8 screens implemented; 25+ buttons audited with active callbacks; Light/Dark theme supported. | **Achieved** |
| **O6** | Deliver a clean, modular, OOP-structured Python codebase verified by repeatable automated tests and accompanied by full IT301 documentation. | Maintainability, quality, and oral defense readiness. | `45` source files (`7,117` lines), `7` test files (`1,320` lines), zero GUI-to-DB layering violations, `31/31` passing tests. | **Achieved** |

### Scope Boundaries

- **Included (In Scope):** Single-workstation desktop operation; Vehicle Management; Maintenance Records; Preventive Maintenance Scheduling (with optional recurrence auto-renewal); Chronological Service History; Expense Tracking & Visual Category Bars; Multi-Criteria Search & Filtering; Live Overview Dashboard; Maintenance & Expense Reports with CSV/TXT export; Settings & Lookup Management (categories and workshops).
- **Excluded (Out of Scope for Realism):** Multi-user authentication servers or concurrent networked access; cloud synchronization or mobile companion apps; automated SMS/email/push reminders; GPS/OBD-II hardware telemetry; accounting/ERP payment integrations; machine learning predictive failure models (explicitly optional in the IT301 guidelines).

---

## 5. Functional Requirements

The application delivers **eight functional modules** (plus cross-cutting validation and feedback), exceeding the IT301 minimum requirement of **at least five meaningful functional features beyond navigation**.

### 5.1 Use Case Diagram

```mermaid
flowchart LR
    USER["Desktop User (Owner / Fleet Coordinator)"]

    subgraph SYS["Vehicle Maintenance Management System (Desktop App)"]
        UC1(["Manage Vehicles (Add, View, Edit, Delete, Odometer)"])
        UC2(["Manage Maintenance Records (Log, View, Edit, Delete)"])
        UC3(["Manage Schedules & Recurring Milestones"])
        UC4(["Fulfill Pending Schedule as Completed Record"])
        UC5(["View Per-Vehicle Service History & Coverage"])
        UC6(["Track Expenses & Spending Breakdowns"])
        UC7(["Search & Filter Vehicles, Records & Schedules"])
        UC8(["View Live Dashboard KPIs & Alerts"])
        UC9(["Generate Maintenance & Expense Reports"])
        UC10(["Export Reports to CSV / TXT Files"])
        UC11(["Manage Settings, Categories & Providers"])
    end

    USER --> UC1
    USER --> UC2
    USER --> UC3
    USER --> UC4
    USER --> UC5
    USER --> UC6
    USER --> UC7
    USER --> UC8
    USER --> UC9
    USER --> UC11

    UC4 -.->|"<<include>>"| UC2
    UC4 -.->|"<<include>>"| UC3
    UC9 -.->|"<<extend>>"| UC10
    UC1 -.->|"<<include>>"| UC7
    UC2 -.->|"<<include>>"| UC7
    UC3 -.->|"<<include>>"| UC7
```

### 5.2 Functional Requirements Specification Matrix

| Module | ID | Requirement Description | Priority | Implemented |
|---|---|---|---|---|
| **1. Vehicle Management** | `FR-VM-01` | Add vehicle profile with plate/VIN normalization and duplicate rejection. | Mandatory | Yes (`vehicles_view.py`, `VehicleService`) |
| | `FR-VM-02` | View all vehicles in a sortable/scrollable table with status tags. | Mandatory | Yes |
| | `FR-VM-03` | Edit vehicle details including optional controlled odometer rollback checkbox. | Mandatory | Yes |
| | `FR-VM-04` | Delete vehicle with confirmation dialog; block deletion if service history exists (`ON DELETE RESTRICT`). | Mandatory | Yes |
| | `FR-VM-05` | Quick odometer update dialog without opening full edit form. | Optional | Yes |
| | `FR-VM-06` | Lifecycle status management (`Active`, `Inactive`, `Sold`). | Optional | Yes |
| **2. Maintenance Management** | `FR-MM-01` | Log completed maintenance linked to vehicle, category, optional provider, and optional schedule; atomically bump odometer if higher. | Mandatory | Yes (`maintenance_view.py`, `MaintenanceService`) |
| | `FR-MM-02` | View completed maintenance records with joined readable names. | Mandatory | Yes |
| | `FR-MM-03` | Edit existing maintenance record with cross-vehicle schedule & odometer timeline guards. | Mandatory | Yes |
| | `FR-MM-04` | Delete maintenance record after confirmation, refreshing totals immediately. | Mandatory | Yes |
| | `FR-MM-05` | Pre-fill Maintenance form directly from a Pending schedule (`Mark Completed`). | Optional | Yes |
| | `FR-MM-06` | Duplicate-entry detection warning (same vehicle, category, date, odometer, cost). | Optional | Yes |
| **3. Maintenance Scheduling** | `FR-MS-01` | Create schedule requiring at least `due_date` or `due_odometer`, with optional recurrence intervals (days/km) and preferred provider. | Mandatory | Yes (`schedules_view.py`, `ScheduleService`) |
| | `FR-MS-02` | View pending/all schedules annotated dynamically as *Overdue*, *Due Soon*, or *Up to Date*. | Mandatory | Yes |
| | `FR-MS-03` | Edit/reschedule Pending or Cancelled tasks; block editing Completed tasks. | Mandatory | Yes |
| | `FR-MS-04` | Cancel or permanently delete schedules with confirmation prompt. | Mandatory | Yes |
| | `FR-MS-05` | Automatically create next recurring schedule upon fulfilling a recurring task. | Optional | Yes |
| | `FR-MS-06` | Project future recurring milestones using an iterative `while` loop (`Project Future`). | Optional | Yes |
| **4. Service History** | `FR-SH-01` | Display chronological per-vehicle maintenance timeline with Newest/Oldest sort toggle. | Mandatory | Yes (`history_view.py`) |
| | `FR-SH-02` | Display summary KPI strip (total services, last date, cumulative cost, average cost). | Mandatory | Yes |
| | `FR-SH-03` | Click any row to inspect full work description, invoice ref, provider, and notes. | Mandatory | Yes |
| | `FR-SH-04` | Display category coverage using Python sets (serviced vs. scheduled not yet completed). | Optional | Yes |
| **5. Expense Tracking** | `FR-ET-01` | Record validated non-negative monetary costs (2 decimal places; `0.00` allowed for warranty work). | Mandatory | Yes (`expenses_view.py`, `ReportService`) |
| | `FR-ET-02` | Compute total, count, average, min, and max expenses dynamically. | Mandatory | Yes |
| | `FR-ET-03` | Group spending by category (visual progress bars), vehicle, and `YYYY-MM` period. | Mandatory | Yes |
| **6. Search & Filtering** | `FR-SF-01` | Case-insensitive vehicle search (plate, make, model, year, VIN) + status filter. | Mandatory | Yes (`search_bar.py`) |
| | `FR-SF-02` | Combined maintenance record filtering (vehicle, category, date range, keyword). | Mandatory | Yes |
| | `FR-SF-03` | Schedule filtering by vehicle, workflow status, urgency status, and keyword. | Mandatory | Yes |
| | `FR-SF-04` | Single-click Reset control restoring full unfiltered datasets. | Mandatory | Yes |
| **7. Dashboard** | `FR-DB-01` | Live KPI cards (total vehicles, active count, services, expenses, overdue, due soon). | Mandatory | Yes (`dashboard_view.py`) |
| | `FR-DB-02` | Prioritized Overdue & Due Soon alerts table linking directly to Scheduling. | Mandatory | Yes |
| | `FR-DB-03` | Recent service activity panel (latest 5 logs) linking to Maintenance Records. | Mandatory | Yes |
| | `FR-DB-04` | Quick action buttons (`+ Add Vehicle`, `+ Log Service`, `+ Schedule Task`, `View Expenses`, `Open Reports`). | Mandatory | Yes |
| **8. Reports & Settings** | `FR-RP-01` | Generate Maintenance Summary Report (all or single vehicle, optional date range). | Mandatory | Yes (`reports_view.py`) |
| | `FR-RP-02` | Generate Expense Summary Report with totals, category, monthly, and top expenses. | Mandatory | Yes |
| | `FR-RP-03` | Export generated reports to UTF-8 CSV or formatted TXT via native Save dialog. | Mandatory | Yes |
| | `FR-RP-04` | Clear empty-data notices when filters match zero records. | Mandatory | Yes |
| | `FR-ST-01` | Persist JSON preferences (currency, distance unit, alert thresholds, Light/Dark mode) and full CRUD for custom categories and providers. | Supporting | Yes (`settings_view.py`) |
| **Cross-Cutting** | `FR-VF-01..03` | Multi-layer input validation, invalid-operation blocking, and clear user feedback dialogs. | Mandatory | Yes |

*(Note on `distance_unit`: Stored odometer/interval values use one canonical numeric unit internally; changing `distance_unit` in Settings updates display labels cleanly across views without mutating historical integers.)*

---

## 6. Non-Functional Requirements

| Category | ID | Requirement Summary | Verification Method |
|---|---|---|---|
| **Usability** | `NFR-US-01..05` | Intuitive desktop navigation; plain non-technical messages; uniform terminology (*Add*, *Edit*, *Delete*, *Reset*, *Export*); mandatory confirmation before destructive deletes. | Code audit & GUI flow tests (`test_gui_flows.py`). |
| **Performance** | `NFR-PF-01..04` | Fast local startup, responsive CRUD/filtering on personal and small-fleet datasets, lightweight resource footprint, and 6 targeted SQLite indexes for common queries. | Automated suite runs 31 tests incl. DB & GUI init in `4.597s`; indexes verified in `connection.py` & `schema.sql`. |
| **Reliability** | `NFR-RL-01..05` | 100% offline operation; crash-free handling of invalid inputs; durable SQLite commits; clean auto-initialization when `data/maintenance.db` or `data/settings.json` is absent; minimal dependencies. | `main.py --check-db`, corrupt/missing settings recovery test, and fresh temp-DB test runs. |
| **Data Integrity** | `NFR-DI-01..05` | Normalized 3NF schema; `PRAGMA foreign_keys = ON` per connection; case-insensitive uniqueness; non-blank `CHECK` constraints; atomic multi-step transactions; immediate cross-view refresh via `notify_data_changed()`. | `test_database.py`, rollback test in `test_qa_audit.py`, and `test_repositories.py`. |
| **Maintainability** | `NFR-MT-01..05` | Strict 4-layer OOP separation (`GUI → Services → Repositories → SQLite`); focused modules; type annotations and docstrings; automated unit & integration tests. | AST isolation test (`test_oop_layer_isolation_in_gui`) confirming zero `sqlite3`/`database.*` imports inside `gui/`. |
| **Security** | `NFR-SC-01..05` | Parameterized SQL (`?` placeholders) across every query; safe input normalization; user-chosen export paths via `filedialog`; no hard-coded secrets; minimal vetted dependency (`customtkinter`). | SQL-injection input test (`' OR '1'='1` returns `[]`) and full repository code review. |
| **Error Handling** | `NFR-EH-01..05` | Custom exception hierarchy (`AppError` base class); zero bare `except:` clauses; actionable dialogs preserving form data on failure; local diagnostic logging (`data/app.log`); global `report_callback_exception` hook. | Verified across `test_qa_audit.py` and static scan showing zero bare `except:` clauses. |
| **Interface Design** | `NFR-ID-01..05` | Cohesive Light/Dark color palette (`gui/theme.py`); `Segoe UI` & `Consolas` typography; persistent dark sidebar with active highlight and live overdue badge; semantic row color cues paired with text labels; min window `1040×640`. | Live instantiation smoke checks + theme toggle test (`Light`/`Dark`). *(Final visual spacing check recommended interactively on Windows.)* |

---

## 7. System Architecture

### 7.1 Architectural Style

The application follows a **strict 4-layer Object-Oriented Architecture** with downward-only dependencies:

- **Presentation Layer (`gui/`)** imports only **Services**, **Models**, and **Utils**—never `sqlite3` or `database.*`.
- **Business Logic Layer (`services/`)** orchestrates workflows, domain rules, transactions, scheduling math, aggregations, and file export coordination.
- **Data Access Layer (`database/`)** encapsulates `DatabaseManager` and five table-focused Repositories using parameterized SQLite queries.
- **Local Persistence Layer (`data/` & user exports)** stores `maintenance.db`, `settings.json`, `app.log`, and user-exported CSV/TXT files.

This design keeps UI callbacks clean, isolates SQL inside repositories, allows full automated testing of business rules without opening a desktop window, and divides cleanly across a 2–3 student team.

### 7.2 System Architecture Diagram (Mermaid)

```mermaid
flowchart TD
    USER["Desktop User (Owner / Fleet Coordinator)"]

    subgraph PL["Presentation Layer (CustomTkinter GUI - gui/)"]
        APP["VehicleMaintenanceApp (gui/app.py)<br/>Sidebar Navigation, Theme Toggle, Live Refresh"]
        VIEWS["8 Module Views (gui/views/)<br/>Dashboard, Vehicles, Maintenance, Schedules,<br/>History, Expenses, Reports, Settings"]
        COMP["Reusable Components (gui/components/)<br/>DataTable, StatCard, SearchBar, BaseModalDialog"]
    end

    subgraph BLL["Business Logic Layer (OOP Services - services/)"]
        VS["VehicleService"]
        MS["MaintenanceService"]
        SS["ScheduleService"]
        RS["ReportService"]
        LS["LookupService"]
        CFG["SettingsService"]
    end

    subgraph XC["Domain Models & Utilities (models/ & utils/)"]
        MODELS["5 Dataclass Models<br/>Vehicle, ServiceCategory, ServiceProvider,<br/>MaintenanceSchedule, MaintenanceRecord"]
        UTILS["Validators, String Helpers, Date Helpers,<br/>Custom Exceptions, Logger, File Manager"]
    end

    subgraph DAL["Data Access Layer (SQLite Repositories - database/)"]
        DB["DatabaseManager (connection.py)<br/>PRAGMA foreign_keys, Schema Init, Transactions"]
        REPOS["5 Repositories<br/>Vehicle, Category, Provider, Schedule, Record"]
    end

    subgraph STORE["Local Persistence Layer"]
        SQLITE["data/maintenance.db (SQLite 3)"]
        JSON["data/settings.json (JSON Preferences)"]
        LOG["data/app.log (Diagnostic Log)"]
        EXPORTS["Exported Reports (CSV / TXT)"]
    end

    USER <-->|"Forms, buttons, filters, dialogs"| PL
    APP --- VIEWS
    VIEWS --- COMP

    PL -->|"Invokes service methods"| BLL
    BLL -->|"Returns models, KPIs & report dicts"| PL

    BLL --> MODELS
    BLL --> UTILS
    REPOS --> MODELS
    REPOS --> UTILS
    PL -.->|"Displays domain exceptions & formats"| UTILS

    BLL -->|"Calls CRUD / Search / Aggregate"| REPOS
    MS -->|"Coordinates atomic transaction()"| DB
    REPOS -->|"Parameterized SQL via"| DB

    DB <-->|"SQL reads/writes & ACID commits"| SQLITE
    UTILS <-->|"Read / Write"| JSON
    UTILS -->|"Write reports"| EXPORTS
    UTILS -.->|"Append errors/info"| LOG
```

### 7.3 Inter-Layer Communication & Error Propagation

1. **Composition Root (`main.py`):** `build_services()` initializes `DatabaseManager`, runs `initialize_database()`, instantiates the 5 repositories and 6 services, and injects the services into `VehicleMaintenanceApp`. Passing `--check-db` runs a headless diagnostic summary without launching Tkinter.
2. **GUI ↔ Business Logic:** Views collect user form strings and pass them to Service methods. After any write succeeds, `app.notify_data_changed()` updates both the sidebar overdue badge and the active view immediately. When a Service raises an `AppError` subclass (`ValidationError`, `DuplicateRecordError`, `ConstraintError`, `NotFoundError`, `DatabaseError`, or `FileOperationError`), the modal dialog catches it, displays a clear error dialog, and keeps the user's already-entered values intact so mistakes can be corrected quickly.
3. **Business Logic ↔ Database:** Services call intent-based repository methods rather than writing SQL. Multi-step operations—specifically logging a completed maintenance record, bumping `vehicles.current_odometer`, marking a linked schedule `Completed`, and optionally creating the next recurring schedule—run inside a single `DatabaseManager.transaction()` context manager so any failure rolls back **all** steps atomically.
4. **Unexpected Error Fallback:** `VehicleMaintenanceApp` overrides `report_callback_exception` to log full tracebacks to `data/app.log` while displaying a polite, non-technical error dialog.

### 7.4 Project Structure Summary

The completed project contains **`52` Python files (`8,437` physical lines)**: **`45` source files (`7,117` lines)**, **`7` test files (`1,320` lines)**, plus **`database/schema.sql` (`134` lines)**.

| Directory / File | Responsibility |
|---|---|
| `main.py` | Application entry point, dependency wiring, and `--check-db` CLI mode. |
| `models/` (5 models) | Typed OOP `@dataclass` entities (`Vehicle`, `ServiceCategory`, `ServiceProvider`, `MaintenanceSchedule`, `MaintenanceRecord`) with `from_row()` mappers. |
| `database/` (`connection.py`, `schema.sql`, 5 repositories) | SQLite connection/transaction manager, idempotent schema initialization, standalone DDL script, and parameterized CRUD/search/aggregate repositories. |
| `services/` (6 services) | Business rules, urgency evaluation, recurring milestone projection, atomic maintenance logging, expense/dashboard/report assembly, and JSON settings management. |
| `utils/` (6 modules) | Validators, string helpers, date helpers, custom exception hierarchy, JSON/CSV/TXT file manager, and file logger. |
| `gui/` (`app.py`, `theme.py`, 4 components, 8 views) | Complete CustomTkinter desktop interface with reusable widgets and responsive layout. |
| `resources/` & `data/` | Default JSON settings template, asset credits log, runtime `maintenance.db`, `settings.json`, and `app.log`. |
| `tests/` (6 test modules) | 31 automated unit, repository, service, QA regression, and end-to-end GUI flow tests. |

---

## 8. Database Design

### 8.1 Relational Design Rationale

The database uses **SQLite 3** (`data/maintenance.db`) in **Third Normal Form (3NF)** with **five normalized tables**:

- **No separate `expenses` table:** Every cost belongs to a recorded maintenance event in `maintenance_records`. Storing `cost` there establishes a single source of truth so totals never drift out of sync.
- **No separate `service_history` table:** History is a chronological per-vehicle query over `maintenance_records` joined with `vehicles`, `service_categories`, and `service_providers`.
- **Dynamic urgency instead of stored status:** `maintenance_schedules.schedule_status` stores only durable workflow state (`Pending`, `Completed`, `Cancelled`). Urgency (*Overdue*, *Due Soon*, *Up to Date*) is computed dynamically by `ScheduleService.evaluate_urgency()` against today's date and `vehicles.current_odometer`, guaranteeing it is never stale.
- **SQLite type discipline:** ISO-8601 `TEXT` (`YYYY-MM-DD` and `YYYY-MM-DD HH:MM:SS`) ensures accurate lexicographic sorting and range queries; booleans use `INTEGER` (`0`/`1`); monetary costs use `REAL` rounded to 2 decimal places in Python.
- **Mandatory integrity pragma:** Every connection opened by `DatabaseManager.get_connection()` executes `PRAGMA foreign_keys = ON`.
- **Standalone creation script:** `database/schema.sql` mirrors `database/connection.py` identically (verified by automated parity test `test_standalone_schema_sql_matches_initializer`).

### 8.2 Entity Relationship Diagram (Mermaid — Final Schema v1.0)

```mermaid
erDiagram
    VEHICLES ||--o{ MAINTENANCE_SCHEDULES : "has scheduled"
    VEHICLES ||--o{ MAINTENANCE_RECORDS : "accumulates history"
    SERVICE_CATEGORIES ||--o{ MAINTENANCE_SCHEDULES : "classifies"
    SERVICE_CATEGORIES ||--o{ MAINTENANCE_RECORDS : "classifies"
    SERVICE_PROVIDERS |o--o{ MAINTENANCE_SCHEDULES : "preferred for"
    SERVICE_PROVIDERS |o--o{ MAINTENANCE_RECORDS : "performs"
    MAINTENANCE_SCHEDULES |o--o| MAINTENANCE_RECORDS : "fulfilled by"

    VEHICLES {
        INTEGER vehicle_id PK "AUTOINCREMENT"
        TEXT plate_number UK "NOT NULL, NOCASE, non-blank"
        TEXT make "NOT NULL, non-blank"
        TEXT model "NOT NULL, non-blank"
        INTEGER year "NOT NULL, CHECK 1900..2100"
        TEXT fuel_type "NOT NULL, CHECK allowed list"
        TEXT vin UK "NULL allowed, NOCASE, non-blank"
        INTEGER current_odometer "NOT NULL, DEFAULT 0, CHECK >= 0"
        TEXT status "NOT NULL, DEFAULT Active"
        TEXT notes "NULL allowed"
        TEXT created_at "NOT NULL, ISO-8601"
        TEXT updated_at "NOT NULL, ISO-8601"
    }

    SERVICE_CATEGORIES {
        INTEGER category_id PK "AUTOINCREMENT"
        TEXT name UK "NOT NULL, NOCASE, non-blank"
        TEXT description "NULL allowed"
        INTEGER is_default "NOT NULL, DEFAULT 0, CHECK 0 or 1"
        TEXT created_at "NOT NULL, ISO-8601"
        TEXT updated_at "NOT NULL, ISO-8601"
    }

    SERVICE_PROVIDERS {
        INTEGER provider_id PK "AUTOINCREMENT"
        TEXT name UK "NOT NULL, NOCASE, non-blank"
        TEXT phone "NULL allowed"
        TEXT address "NULL allowed"
        TEXT notes "NULL allowed"
        TEXT created_at "NOT NULL, ISO-8601"
        TEXT updated_at "NOT NULL, ISO-8601"
    }

    MAINTENANCE_SCHEDULES {
        INTEGER schedule_id PK "AUTOINCREMENT"
        INTEGER vehicle_id FK "NOT NULL, ON DELETE CASCADE"
        INTEGER category_id FK "NOT NULL, ON DELETE RESTRICT"
        INTEGER provider_id FK "NULL allowed, ON DELETE SET NULL"
        TEXT title "NOT NULL, non-blank"
        TEXT due_date "NULL allowed, GLOB YYYY-MM-DD"
        INTEGER due_odometer "NULL allowed, CHECK >= 0"
        INTEGER recurrence_interval_days "NULL allowed, CHECK > 0"
        INTEGER recurrence_interval_km "NULL allowed, CHECK > 0"
        TEXT schedule_status "NOT NULL, DEFAULT Pending"
        TEXT notes "NULL allowed"
        TEXT created_at "NOT NULL, ISO-8601"
        TEXT updated_at "NOT NULL, ISO-8601"
    }

    MAINTENANCE_RECORDS {
        INTEGER record_id PK "AUTOINCREMENT"
        INTEGER vehicle_id FK "NOT NULL, ON DELETE RESTRICT"
        INTEGER category_id FK "NOT NULL, ON DELETE RESTRICT"
        INTEGER provider_id FK "NULL allowed, ON DELETE SET NULL"
        INTEGER schedule_id FK "NULL allowed, UNIQUE, ON DELETE SET NULL"
        TEXT service_date "NOT NULL, GLOB YYYY-MM-DD"
        INTEGER odometer_at_service "NOT NULL, CHECK >= 0"
        REAL cost "NOT NULL, DEFAULT 0.0, CHECK >= 0"
        TEXT description "NOT NULL, non-blank"
        TEXT invoice_ref "NULL allowed"
        TEXT notes "NULL allowed"
        TEXT created_at "NOT NULL, ISO-8601"
        TEXT updated_at "NOT NULL, ISO-8601"
    }
```

### 8.3 Table, Constraint & Referential Integrity Summary

| Table | Primary Key | Key Constraints & Seed Rules |
|---|---|---|
| `vehicles` | `vehicle_id` | `plate_number` `UNIQUE COLLATE NOCASE` (normalized); `vin` `UNIQUE COLLATE NOCASE` (`NULL` when blank); `year` `1900..2100` (app: `<= current_year + 1`); `fuel_type` in 5 choices; `status` in `('Active','Inactive','Sold')`; `current_odometer >= 0`; non-blank `CHECK`s. |
| `service_categories` | `category_id` | `name` `UNIQUE COLLATE NOCASE`; `is_default` in `(0, 1)`. Seeded idempotently with **10 built-in categories** (*Oil Change*, *Brake Service*, *Tire Service*, *Battery*, *General Inspection*, *Engine & Drivetrain*, *Air & Fluid Filters*, *Electrical & Lighting*, *Air Conditioning*, *Other Repair*). Built-in categories cannot be deleted. |
| `service_providers` | `provider_id` | `name` `UNIQUE COLLATE NOCASE`; optional phone, address, notes; uniform `created_at`/`updated_at`. |
| `maintenance_schedules` | `schedule_id` | FKs: `vehicle_id` (`ON DELETE CASCADE`), `category_id` (`ON DELETE RESTRICT`), `provider_id` (`ON DELETE SET NULL`). Table-level `CHECK (due_date IS NOT NULL OR due_odometer IS NOT NULL)`. `GLOB` check on `due_date`. Positive recurrence intervals. |
| `maintenance_records` | `record_id` | FKs: `vehicle_id` (`ON DELETE RESTRICT`), `category_id` (`ON DELETE RESTRICT`), `provider_id` (`ON DELETE SET NULL`), `schedule_id` (`UNIQUE`, `ON DELETE SET NULL` — enforces strict `0..1 : 0..1` fulfillment). `cost >= 0`, `odometer_at_service >= 0`, `GLOB` check on `service_date`. |

### 8.4 Performance Indexes (6 Indexes)

1. `idx_vehicles_status` on `vehicles(status)`
2. `idx_schedules_vehicle_status_due` on `maintenance_schedules(vehicle_id, schedule_status, due_date)`
3. `idx_schedules_due_date` on `maintenance_schedules(due_date)`
4. `idx_records_vehicle_date` on `maintenance_records(vehicle_id, service_date)`
5. `idx_records_category` on `maintenance_records(category_id)`
6. `idx_records_service_date` on `maintenance_records(service_date)`

### 8.5 CRUD & Search Operations

- **Create / Update / Delete:** Implemented in all 5 repositories with `?` parameterized bindings, explicit timestamp management, and `sqlite3.IntegrityError` translation into friendly exceptions (`DuplicateRecordError`, `ConstraintError`, `ValidationError`).
- **Search & Multi-Criteria Filtering:** `VehicleRepository.search()`, `ProviderRepository.search()`, `ScheduleRepository.filter_schedules()`, and `MaintenanceRecordRepository.filter_records()` dynamically build `WHERE` clauses binding only populated filter values, preventing SQL injection and returning empty lists cleanly when nothing matches.
- **Expense & History Aggregations:** `MaintenanceRecordRepository` executes SQL `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `GROUP BY`, and `substr(service_date, 1, 7)` queries to power Dashboard KPIs, Expenses breakdowns, and Reports.

---

## 9. Implementation

### 9.1 Technology Stack & Runtime Versions

| Component | Technology | Verified Version |
|---|---|---|
| Programming Language | Python | `3.14.7` |
| GUI Framework | CustomTkinter (with `darkdetect`, `packaging`) | `6.0.0` (`darkdetect 0.8.0`, `packaging 26.4`) |
| Relational Database | SQLite (via Python `sqlite3`) | `3.50.4` |
| Testing Framework | Python `unittest` + `unittest.mock` + `ast` | Built-in standard library |
| Supporting Stdlib Modules | `tkinter`, `datetime`, `json`, `csv`, `pathlib`, `logging`, `contextlib`, `dataclasses`, `math`, `re` | Built-in standard library |

### 9.2 Mapping of Mandatory IT301 Python Concepts

Every required concept from Section 3.2 of the IT301 guidelines is used **meaningfully** to solve real application tasks:

| IT301 Concept | Exact Source File(s) & Real Application Role |
|---|---|
| **1. Variables & Data Types** | `int` (odometers, intervals, years, IDs), `float` (costs, totals), `bool` (flags, checkboxes, `is_default`), `str` (plates, descriptions, ISO dates), `date` objects across `models/`, `utils/`, `services/`, and `gui/`. |
| **2. Input & Output** | Modal CustomTkinter entry forms, search/filter bars, dropdowns, confirmation dialogs, `DataTable` displays, `StatCard` KPIs, monospace report preview, CSV/TXT exports, and `--check-db` console output. |
| **3. Conditional Statements (`if`/`elif`/`else`)** | `ScheduleService.evaluate_urgency()` (classifies *Overdue* / *Due Soon* / *Up to Date* by date & mileage); `MaintenanceService.log_maintenance()` (checks duplicates, odometer bumps, recurrence renewal); `ReportService.format_report_as_text()` (handles report types & empty states); all validator guards. |
| **4. Loops (`for` & `while`)** | **`for` loops:** Evaluating urgency across schedules, checking chronological odometer timelines (`_check_odometer_timeline`), grouping vehicles by plate prefix, populating table rows, and exporting CSV rows.<br>**`while` loops:** `ScheduleService.project_recurring_milestones()` steps forward through recurring dates/mileages; `resolve_non_conflicting_path()` in `utils/file_manager.py` increments `_1`, `_2`, ... until finding a free export filename. |
| **5. Functions** | Reusable focused functions in `utils/validators.py`, `utils/string_helpers.py`, `utils/date_helpers.py`, `utils/file_manager.py`, and `gui/components/dialogs.py`. |
| **6. Data Structures** | **Lists:** Filtered vehicles, sorted schedules, prioritized alerts, service histories, milestones, report lines.<br>**Tuples:** Immutable `FUEL_TYPES`, `VEHICLE_STATUSES`, `SCHEDULE_STATUSES`, `URGENCY_ORDER`, `NAV_ITEMS`, `DEFAULT_SERVICE_CATEGORIES`, CSV headers, and `(step, due_date, due_km)` milestone tuples.<br>**Sets:** `ReportService.get_category_coverage()` computes `scheduled - completed` and `scheduled & completed`; `get_vehicle_history_summary()` deduplicates categories; validator membership sets.<br>**Dictionaries:** `COLORS`, `ROW_STATUS_COLORS`, `URGENCY_PRIORITY`, KPI summaries, `by_category`, `by_month`, `group_vehicles_by_prefix()`, form pre-fill payloads, and JSON settings. |
| **7. String Processing (methods, indexing, slicing)** | Methods (`.strip()`, `.upper()`, `.split()`, `.join()`, `.find()`, regex separator cleanup) in `normalize_plate()` and `normalize_vin()`. Indexing & slicing: `parse_iso_date()` checks `[4]` and `[7]`; `extract_year_month()` slices `[:7]`; `extract_plate_prefix()` slices plate prefixes; `truncate_preview()` slices long descriptions for readable table columns. |
| **8. Exception Handling (`try`/`except`)** | Custom hierarchy in `utils/exceptions.py`; atomic rollback inside `DatabaseManager.transaction()`; SQLite `IntegrityError` translation in repositories; `OSError`/`JSONDecodeError` handling in `utils/file_manager.py`; GUI form handlers and global `report_callback_exception`. |
| **9. File Handling (read & write)** | **Read:** `load_settings()` reads `data/settings.json` (and fallback `resources/default_settings.json`); `read_text_file()` reads exported text files back.<br>**Write:** `SettingsService.update()` writes `data/settings.json`; `ReportService.export_report_to_csv()` and `export_report_to_txt()` write UTF-8 exports; `utils/logger.py` appends diagnostic entries to `data/app.log`. |
| **10. Object-Oriented Programming (OOP)** | `DatabaseManager`, 5 `@dataclass` models with `from_row()` class methods, 5 Repository classes, 6 Service classes, custom exception inheritance tree, reusable widget subclasses (`StatCard`, `SearchBar`, `DataTable`, `BaseModalDialog`), 8 view classes, and `VehicleMaintenanceApp`. |

### 9.3 Graphical User Interface (8 Screens)

All **7 mandatory IT301 GUI components** are implemented inside a modern dark-sidebar shell (`1260×760`, min `1040×640`) with Light/Dark mode switching and a live sidebar overdue/due-soon indicator:

1. **Dashboard (`dashboard_view.py`)** — 5 live KPI cards, Quick Navigation panel, quick-create buttons, prioritized Alerts table, and Recent Service Activity table.
2. **Vehicles (`vehicles_view.py`)** — Search, status filter, Reset, table, Add/Edit modal (with controlled odometer rollback toggle), Quick Odometer Update, View History jump, and guarded Delete.
3. **Maintenance Records (`maintenance_view.py`)** — Search, vehicle/category/date-range filters, Add/Edit modal (auto-fills odometer on vehicle change, supports schedule fulfillment & auto-renewal checkbox, warns on duplicates), live footer total, and Delete confirmation.
4. **Maintenance Scheduling (`schedules_view.py`)** — Search, vehicle/status/urgency filters, color-coded urgency rows, Add/Edit modal (including Pending/Cancelled reactivation), *Mark Completed* workflow, *Project Future* milestone dialog, Cancel, and Delete.
5. **Service History (`history_view.py`)** — Vehicle selector, Newest/Oldest sort toggle, 4 KPI cards, set-based category coverage summary, timeline table, and row-click detail inspector.
6. **Expenses (`expenses_view.py`)** — Vehicle & date-range filters, 4 expense KPI cards, dynamic horizontal category progress bars, vehicle breakdown table, and monthly (`YYYY-MM`) spending table.
7. **Reports (`reports_view.py`)** — Report type & scope selectors, date-range filters (auto-syncing on option change), formatted monospace preview, empty-data notices, and Export to CSV / TXT buttons.
8. **Settings & Lookups (`settings_view.py`)** — JSON preferences editor (currency, distance unit, due-soon thresholds, Light/Dark/System mode) plus dedicated Add/Edit/Delete modal forms for Service Categories and Service Providers.

### 9.4 Application Screenshots (To Be Inserted by Team Before PDF Export)

> **Honesty Note:** Automated verification ran in headless mode (`app.withdraw()`). Capture genuine screenshots on Windows via `python main.py` (with realistic sample vehicles/records entered) and replace the placeholders below before exporting your final PDF:

- `[Insert Screenshot 1: Dashboard screen showing KPI cards, Overdue/Due Soon alerts, and Recent Service Activity]`
- `[Insert Screenshot 2: Vehicles screen and Add/Edit Vehicle modal dialog]`
- `[Insert Screenshot 3: Maintenance Scheduling screen showing color-coded urgency tags and Projected Milestones dialog]`
- `[Insert Screenshot 4: Maintenance Records screen showing multi-criteria filters and Log Service modal]`
- `[Insert Screenshot 5: Service History timeline, category coverage summary, and selected record details]`
- `[Insert Screenshot 6: Expenses screen showing category spending bars, vehicle table, and monthly table]`
- `[Insert Screenshot 7: Reports screen displaying a generated Expense Summary Report preview]`
- `[Insert Screenshot 8: Input validation or guarded Delete error dialog (e.g., blocking deletion of vehicle with history)]`

---

## 10. Testing and Results

### 10.1 Automated Test Suite Execution

All tests were executed inside the project's virtual environment using:

```powershell
python -m compileall -q main.py gui database models services utils tests
python main.py --check-db
python -m unittest discover -s tests -v
```

- **Compilation result:** Exit code `0` (zero syntax errors across all packages).
- **Database health check (`--check-db`):** Exit code `0` — SQLite `3.50.4`, `Foreign keys active: True`, 5 tables, 6 indexes, 10 seeded default categories.
- **Automated suite result:** **`31 / 31` tests passed in `4.597s`** across 6 test modules:
  - `test_database.py` — 7 tests (connection, idempotent init, `schema.sql` parity, uniqueness, FK `RESTRICT`, `UNIQUE(schedule_id)`, check constraints).
  - `test_validators.py` — 7 tests (string normalization/slicing, date helpers, cost rounding, invalid-input rejection, future service date guard).
  - `test_repositories.py` — 4 tests (full CRUD across all 5 tables, SQL injection check, history ordering, multi-criteria filtering, expense aggregations, FK policies).
  - `test_services.py` — 5 tests (settings validation, plate-prefix grouping, urgency sorting, `while`-loop projection, atomic fulfillment + renewal, category sets, CSV/TXT export & collision naming).
  - `test_gui_flows.py` — 1 comprehensive 14-step end-to-end GUI workflow test driving real modal dialogs, search/reset, schedule completion, KPI updates, report generation/export, guarded deletion, unselected warnings, and settings/theme persistence.
  - `test_qa_audit.py` — 7 audit & regression tests (validation edge cases, corrupt JSON recovery, transaction rollback, invalid DB/export paths, schedule reactivation, zero-cost warranty, AST OOP layer isolation, recursive check of all `CTkButton` commands).

### 10.2 Detailed Test Results Summary

| Test ID | Area | Test Case Description | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| `TC-01` | Startup | `main.py --check-db` and fresh DB initialization | Creates 5 tables, 6 indexes, 10 default categories; FKs enabled | Exit code `0`, `Foreign keys active: True`, exact schema counts | **PASS** |
| `TC-02` | Startup / Config | Load corrupt JSON (`"{not valid json"`) and invalid types (`due_soon_days="abc"`) | Safely recovers to defaults (`14d / 500km`) without crashing | Recovered defaults verified (`test_corrupt_and_invalid_settings_recovery`) | **PASS** |
| `TC-03` | Database | Compare `database/schema.sql` output against `DatabaseManager.initialize_database()` | Identical tables, indexes, and seed counts | Exact match (`test_standalone_schema_sql_matches_initializer`) | **PASS** |
| `TC-04` | Database | Transaction rollback on mid-write `CHECK` violation & invalid DB directory path | Odometer unchanged (`10000`); invalid path raises `DatabaseError` | Both verified (`test_database_transaction_rollback_and_invalid_path`) | **PASS** |
| `TC-05` | Integrity | Duplicate plate (`abc-101` vs `ABC-101`), blank text, negative cost, second record on same `schedule_id`, delete vehicle with history | All rejected cleanly via `DuplicateRecordError` / `ValidationError` / `ConstraintError` | All rejected; deleting provider preserves records with `NULL` FK | **PASS** |
| `TC-06` | Search / Security | SQL injection payload (`' OR '1'='1`) in vehicle search; multi-criteria record filters | Payload treated literally (returns `[]`); combined filters return exact rows | Exact expected matches (`test_repositories.py`) | **PASS** |
| `TC-07` | Scheduling | Leap years (`2024-02-29` vs `2026-02-29`), urgency sort, `while`-loop milestone projection | Valid leap accepted, invalid rejected; order `Overdue → Due Soon → Up to Date`; 3 milestones | Matched exact expected dates and odometers | **PASS** |
| `TC-08` | Atomic Workflow | Log service from recurring Pending schedule (`21500 km`, `$149.75`) | Record inserted, odometer bumped, old schedule `Completed`, next `Pending` created atomically | All 4 updates confirmed (`test_atomic_log_maintenance_renewal_and_guards`, `test_gui_flows.py`) | **PASS** |
| `TC-09` | Expenses | Multi-vehicle totals, min/max/avg, category/`YYYY-MM` groups, `$0.00` warranty | Exact sums (`$420.50`, `$149.75`, `$0.00` warranty) synced to Dashboard & Expenses | Matched to the cent across all layers | **PASS** |
| `TC-10` | Reports & Files | Empty & populated reports; auto-sync on dropdown change; CSV/TXT export & `_1.csv` collision naming; invalid export/read paths | Empty notices shown; files written cleanly; invalid paths raise `FileOperationError` | All verified (`test_services.py`, `test_qa_audit.py`) | **PASS** |
| `TC-11` | Input Validation | `"---"` plate, `"nan"`, `"inf"`, `"-inf"`, `True`/`False`, year `1850`, `2026-02-30`, future service date, reversed date range, contradictory odometer timeline | Every invalid case raises `ValidationError` | All rejected (`test_validators.py`, `test_validation_regression_fixes`) | **PASS** |
| `TC-12` | OOP Architecture | Static AST scan of all `.py` files under `gui/` | Zero direct imports of `sqlite3` or `database.*` | Zero violations (`test_oop_layer_isolation_in_gui`) | **PASS** |
| `TC-13` | GUI & Buttons | Mount all 8 views, inspect every `CTkButton` command callback, drive full 14-step end-to-end flow, simulate callback exception | All 25+ buttons have callable commands; error dialog shown on exception; zero dead buttons | All verified (`test_gui_flows.py`, `test_all_gui_buttons_wired_and_report_auto_sync`) | **PASS** |

### 10.3 Real Bugs Found & Fixed During Code Review

| # | Bug Identified | Root Cause | Fix Applied |
|---|---|---|---|
| 1 | `validate_cost("nan")` and `validate_cost("inf")` were accepted | `float("nan") < 0` and `float("inf") < 0` both evaluate to `False` in Python. | Added `math.isfinite(amount)` guard in `utils/validators.py`. |
| 2 | Punctuation-only plate (`"---"`) was accepted | Length check passed without verifying alphanumeric content. | Added `any(ch.isalnum() for ch in plate)` check in `validate_plate_number()`. |
| 3 | `bool` values (`True`/`False`) accepted as integers/costs | `bool` inherits from `int` in Python. | Rejected `isinstance(value, bool)` in `validate_non_negative_int()` and `validate_cost()`. |
| 4 | Manually edited `settings.json` with bad value types could crash startup | `load_settings()` only checked JSON syntax, not field domain types/ranges. | Extracted `_validate_settings()` in `SettingsService` and validated on load with safe default fallback. |
| 5 | Switching Report Type/Scope after generating a report left stale preview/export data | Option menus lacked change listeners. | Added `_on_report_option_change()` in `gui/views/reports_view.py` to auto-refresh generated reports. |
| 6 | Initial `ExpensesView` read directly from `record_repo` instead of service layer | Shortcut during initial GUI assembly. | Added `ReportService.get_expense_overview()` and removed direct repository access from `gui/`. |
| 7 | Settings categories/providers used sequential input popups with no Edit action | Minimal initial lookup UI. | Replaced with proper `CategoryFormDialog` and `ProviderFormDialog` modals with full Edit support. |

### 10.4 Honest Testing Note (Manual Checks Remaining)

Because automated tests ran with the main window withdrawn (`app.withdraw()`), **two manual checks** should be completed interactively on a Windows desktop before final presentation:
1. Visual inspection of spacing, font rendering, table column widths, scrolling, resizing, and Light/Dark contrast across all 8 screens.
2. Saving an actual CSV and TXT report through Windows' native Save dialog (mocked during automated unit tests).

*(Minor test-runner artifact: Creating and destroying two `CTk()` root instances inside a single Python process during `test_qa_audit.py` prints standard CustomTkinter `bgerror` teardown messages for internal DPI/titlebar timers. This does not occur during normal single-window execution.)*

---

## 11. Challenges and Limitations

### 11.1 Engineering Challenges Encountered

1. **Dual-Trigger Maintenance Urgency Logic:** Evaluating schedules governed by both calendar deadlines and odometer readings—while handling optional missing triggers (`date`-only or `km`-only), leap years, and boundary *Due Soon* windows—required clear branching and thorough unit tests.
2. **Preventing Cross-Layer Coupling in CustomTkinter:** Keeping SQL queries, validation, and aggregation math strictly outside UI button handlers required discipline and refactoring (`ExpensesView` moved onto `ReportService.get_expense_overview()`), enforced permanently by an AST static test.
3. **Atomic Multi-Step Service Logging:** Recording a completed service can affect three tables at once (`maintenance_records`, `vehicles`, and `maintenance_schedules`). Implementing `DatabaseManager.transaction()` with shared optional connection parameters prevented partial updates on error.
4. **SQLite Foreign-Key Default & Unique `NULL`/Blank Trap:** SQLite ignores foreign keys unless `PRAGMA foreign_keys = ON` is run per connection, and empty strings (`""`) collide under `UNIQUE`. Both were solved systematically through `DatabaseManager.get_connection()` and `normalize_optional_text()`.
5. **Cross-View UI Synchronization:** Ensuring Dashboard KPIs, the sidebar overdue badge, History summaries, Expense totals, and Reports immediately reflect every create, edit, or delete required centralizing refresh notifications in `VehicleMaintenanceApp.notify_data_changed()`.

### 11.2 Current System Limitations

- **Single-User Local Desktop Scope:** Embedded SQLite is ideal for one local operator at a time; concurrent multi-user network access is not supported.
- **Canonical Distance Storage Unit:** Odometer values are stored in one canonical internal unit; toggling `km` / `mi` in Settings updates display labels but does not automatically convert historical numeric readings.
- **In-App Alerts Only:** Overdue and due-soon alerts appear inside the desktop application; automated email, SMS, or push notifications are outside project scope.
- **Manual Data Entry:** The system relies on user-entered odometer readings and service records without OBD-II or GPS telemetry.
- **Basic File Export Formats:** Reports export as structured CSV and plain text (no styled PDF invoice generator or embedded `matplotlib` charts in the current release).
- **Floating-Point Currency Storage:** Costs use SQLite `REAL` rounded to 2 decimal places—appropriate for personal/small-fleet totals, though banking-grade systems typically store integer cents or exact `Decimal` representations.

### 11.3 Future Extensions

1. Add **embedded charts** (e.g., `matplotlib`) on the Dashboard and Expenses screens for monthly trend lines and category pie charts.
2. Add **styled PDF report/receipt export** suitable for printing or resale packets.
3. Implement **automatic unit conversion** when switching display preferences between `km` and `mi`.
4. Add **per-vehicle maintenance budgets** with warning indicators when spending approaches a threshold.
5. Add **portable database backup & restore** (JSON/SQLite snapshot import/export) directly from Settings.
6. Offer an **optional local login/backup encryption** feature if shared workstations are targeted.

---

## 12. Conclusion

The **Vehicle Maintenance Management System** successfully delivers a complete, practical, and thoroughly tested desktop application fulfilling the technical requirements of **IT301 – Advanced Programming Tools**. Built with **Python 3.14**, **CustomTkinter 6.0**, and **SQLite 3.50**, the software replaces error-prone manual tracking with a centralized 5-table normalized database, dynamic preventive scheduling, chronological service histories, live expense visibility, multi-criteria search, and exportable CSV/TXT reports across **8 fully wired GUI screens**.

From a software engineering perspective, the project demonstrates disciplined **4-layer OOP architecture**, **parameterized SQL**, **atomic transactions**, **defense-in-depth validation**, **graceful exception handling**, and meaningful application of **all 10 required Python programming concepts**—supported by a verified suite of **31 passing automated tests**.

Before final submission, the team only needs to insert genuine Windows desktop screenshots (Section 9.4), populate real group member names/IDs/contributions and AI-assistance disclosures, confirm presentation timing with Dr. Ahmed Ali Mohammed Warad, and rehearse the 8 mandatory live-demonstration actions so every member can confidently explain the entire system during the oral defense.

---

## 13. References & Acknowledgments

### 13.1 Technical References

1. Python Software Foundation. *Python 3.14 Documentation — `sqlite3`, `tkinter`, `datetime`, `csv`, `json`, `unittest`, and `dataclasses` Modules.* https://docs.python.org/3/
2. SQLite Consortium. *SQLite 3 Documentation — Foreign Key Support, Data Types, Expressions, and CHECK Constraints.* https://www.sqlite.org/docs.html
3. Schimansky, T. *CustomTkinter — Modern UI-Library Based on Tkinter (v6.0.0).* https://github.com/TomSchimansky/CustomTkinter
4. Van Rossum, G., Warsaw, B., & Coghlan, A. *PEP 8 – Style Guide for Python Code.* https://peps.python.org/pep-0008/
5. Warad, A. A. M. (2026–2027). *IT301 – Advanced Programming Tools: Semester Project Guidelines & Assessment Criteria.* Department of Software Engineering.

### 13.2 Libraries, Assets & Academic Integrity Acknowledgments

- **Third-Party Python Packages:** `customtkinter==6.0.0`, `darkdetect==0.8.0`, `packaging==26.4` (all installed via `pip` inside `.venv`).
- **Icons & External Media:** No external icon files are bundled; see `resources/credits.txt`.
- **Datasets:** No external datasets are used; all application data originates dynamically from user input stored in SQLite (or temporary isolated databases during automated tests).
- **AI-Assisted Tools Disclosure *(Complete Before Submission per IT301 Section 13)*:** `[Describe accurately any AI tools used for planning, code generation/review, debugging, or documentation drafting, confirming that the team reviewed, tested, understood, and takes full responsibility for all submitted work.]`
