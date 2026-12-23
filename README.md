# Vehicle Maintenance Management System (IT301)

A standalone desktop application developed with **Python**, **CustomTkinter**, and **SQLite** using a clean **4-layer Object-Oriented Programming (OOP)** architecture. It replaces scattered paper booklets and spreadsheets with a centralized, offline-ready workspace for managing vehicle profiles, preventive maintenance schedules, service histories, maintenance expenses, and exportable summary reports.

- **Course:** IT301 – Advanced Programming Tools (Academic Year 2026–2027)
- **Department:** Software Engineering — Third Year
- **Instructor:** Dr. Ahmed Ali Mohammed Warad

---za1 was here
za1

## 1. Project Description

The **Vehicle Maintenance Management System** helps individual vehicle owners, small business fleet coordinators, and independent workshops keep vehicles safe, reliable, and cost-effective. It tracks vehicle details and current odometer readings, evaluates time- and mileage-based preventive maintenance schedules automatically (_Overdue_, _Due Soon_, _Up to Date_), logs completed repairs with full cost breakdowns, enforces multi-layer input validation and relational integrity, and exports formatted reports to CSV and plain text files.

All data is stored persistently on the local workstation in a normalized **SQLite 3** database with zero server configuration required.

---

## 2. Main Features

The application provides **8 integrated GUI screens** (all backed by live SQLite data—no hardcoded records):

1. **Dashboard (`gui/views/dashboard_view.py`)** — Live KPI cards (total/active vehicles, completed services, total expenses, overdue and due-soon counts), prioritized alerts panel, recent service activity (latest 5 logs), quick-create buttons, and a live sidebar alert badge.
2. **Vehicles (`gui/views/vehicles_view.py`)** — Full CRUD, automatic plate/VIN normalization, lifecycle status (`Active`, `Inactive`, `Sold`), quick odometer update dialog, controlled odometer-rollback checkbox, search/status filtering, jump-to-history, and guarded deletion (`ON DELETE RESTRICT` blocks deleting vehicles with service history).
3. **Maintenance Records (`gui/views/maintenance_view.py`)** — Full CRUD, keyword/vehicle/category/date-range filters, live filtered cost total, duplicate-entry warning, schedule pre-fill support, and **atomic service logging** (inserts record, bumps odometer if higher, marks linked schedule `Completed`, and auto-renews recurring schedules).
4. **Maintenance Scheduling (`gui/views/schedules_view.py`)** — Full CRUD for date- and/or odometer-based tasks, dynamic urgency classification and sorting, recurrence intervals (days/km), _Project Future_ recurring milestone viewer (`while` loop), _Mark Completed_ workflow, Cancel/reactivate status support, and status/urgency/keyword filtering.
5. **Service History (`gui/views/history_view.py`)** — Per-vehicle chronological timeline (`Newest First` / `Oldest First`), 4 summary KPI cards, set-based category coverage summary (serviced vs. scheduled not yet completed), and row-click detail inspector.
6. **Expenses (`gui/views/expenses_view.py`)** — Filtered KPI totals (total, count, average, highest single expense), visual spending-by-category progress bars, spending-by-vehicle table, and monthly (`YYYY-MM`) breakdown table.
7. **Reports (`gui/views/reports_view.py`)** — Generates **Maintenance Summary** and **Expense Summary** reports scoped by vehicle and optional date range, with formatted monospace preview, empty-data notices, auto-refresh on option change, and **UTF-8 CSV / TXT export** via native Save dialogs.
8. **Settings & Lookups (`gui/views/settings_view.py`)** — Persisted JSON preferences (`currency_symbol`, `distance_unit`, `due_soon_days`, `due_soon_km`, `Light` / `Dark` / `System` appearance mode) plus full Add/Edit/Delete modal forms for **Service Categories** and **Service Providers / Workshops**.

---

## 3. Technologies Used

| Component              | Technology                                                                                            | Verified Version              |
| ---------------------- | ----------------------------------------------------------------------------------------------------- | ----------------------------- |
| Programming Language   | Python                                                                                                | `3.14.7` _(requires `3.10+`)_ |
| GUI Framework          | CustomTkinter _(with `darkdetect`, `packaging`)_                                                      | `6.0.0`                       |
| Database Engine        | SQLite (via built-in `sqlite3`)                                                                       | `3.50.4`                      |
| Testing & QA           | `unittest`, `unittest.mock`, `ast`, `compileall`                                                      | Standard Library              |
| Configuration & Export | `json`, `csv`, `logging`, `pathlib`, `datetime`, `re`, `math`, `dataclasses`, `contextlib`, `tkinter` | Standard Library              |

---

## 4. Project Folder Structure

```text
vehicle_maintenance_system/
├── main.py                         # Entry point, dependency wiring & --check-db CLI flag
├── requirements.txt                # Third-party Python dependencies
├── README.md                       # Setup, run, database & project documentation
├── .gitignore                      # Ignores .venv, caches, runtime DB/logs & exports
│
├── database/                       # Data Access Layer (SQLite)
│   ├── __init__.py
│   ├── connection.py               # DatabaseManager, PRAGMA foreign_keys, schema init & transactions
│   ├── schema.sql                  # Standalone SQLite DDL creation & seed script (matches connection.py)
│   ├── vehicle_repository.py       # Parameterized CRUD, search & status counts for vehicles
│   ├── category_repository.py      # CRUD & default-protection for service_categories
│   ├── provider_repository.py      # CRUD & search for service_providers
│   ├── schedule_repository.py      # Joined CRUD & filtering for maintenance_schedules
│   └── record_repository.py        # CRUD, history, multi-filter & expense aggregations
│
├── models/                         # OOP Domain Models (@dataclass entities)
│   ├── __init__.py
│   ├── vehicle.py
│   ├── category.py
│   ├── provider.py
│   ├── schedule.py
│   └── maintenance_record.py
│
├── services/                       # Business Logic Layer (OOP Services)
│   ├── __init__.py
│   ├── vehicle_service.py          # Vehicle workflows, odometer guards & plate-prefix grouping
│   ├── maintenance_service.py      # Atomic logging, timeline validation & recurring renewal
│   ├── schedule_service.py         # Dynamic urgency rules & while-loop milestone projection
│   ├── report_service.py           # Dashboard KPIs, category sets, reports & CSV/TXT export
│   ├── lookup_service.py           # Category & provider business operations
│   └── settings_service.py         # JSON preferences validation & persistence
│
├── utils/                          # Shared Utilities & Cross-Cutting Helpers
│   ├── __init__.py
│   ├── validators.py               # Multi-layer input & domain validation rules
│   ├── string_helpers.py           # Normalization, indexing/slicing, truncation & currency formatting
│   ├── date_helpers.py             # Strict YYYY-MM-DD parsing, YYYY-MM slicing & date math
│   ├── exceptions.py               # Custom AppError exception hierarchy
│   ├── file_manager.py             # JSON read/write, CSV/TXT export & non-conflicting filenames
│   └── logger.py                   # Diagnostic logging to data/app.log
│
├── gui/                            # Presentation Layer (CustomTkinter)
│   ├── __init__.py
│   ├── app.py                      # Main window shell, sidebar nav, theme toggle & refresh hub
│   ├── theme.py                    # Light/Dark colors, typography & spacing tokens
│   ├── components/                 # Reusable widgets
│   │   ├── __init__.py
│   │   ├── data_table.py           # Styled scrollable Treeview with status tags & empty state
│   │   ├── stat_card.py            # Reusable KPI summary card
│   │   ├── search_bar.py           # Search input with Enter trigger & Reset button
│   │   └── dialogs.py              # BaseModalDialog & success/error/warning/confirm dialogs
│   └── views/                      # 8 Module Screens
│       ├── __init__.py
│       ├── dashboard_view.py
│       ├── vehicles_view.py
│       ├── maintenance_view.py
│       ├── schedules_view.py
│       ├── history_view.py
│       ├── expenses_view.py
│       ├── reports_view.py
│       └── settings_view.py
│
├── resources/                      # Static Templates & Credits
│   ├── default_settings.json       # Default JSON preferences template
│   ├── credits.txt                 # Third-party resource attributions
│   └── icons/                      # Optional future icons
│
├── data/                           # Runtime Local Storage (auto-created if missing)
│   ├── maintenance.db              # SQLite 3 database file
│   ├── settings.json               # Active user preferences
│   └── app.log                     # Diagnostic log file
│
├── docs/                           # IT301 Academic Documentation
│   ├── TECHNICAL_REPORT.md         # Complete 13-section Technical Report + Mermaid diagrams
│   └── PRESENTATION.md             # 12-slide presentation deck & speaker notes
│
└── tests/                          # Automated Verification Suite (31 tests)
    ├── __init__.py
    ├── test_database.py            # Schema init, schema.sql parity & DB constraints
    ├── test_validators.py          # Validators, string slicing & date helpers
    ├── test_repositories.py        # Full CRUD, search, history, SQL injection & FK tests
    ├── test_services.py            # Urgency, while-loop projection, atomic renewal & exports
    ├── test_gui_flows.py           # 14-step end-to-end GUI workflow test
    └── test_qa_audit.py            # Regression fixes, AST layer isolation & button wiring audit
```

---

## 5. Installation Requirements

- **Operating System:** Windows 10/11 _(also compatible with macOS and Linux)_
- **Python:** **Python 3.10 or newer** _(verified on Python `3.14.7`)_
- **Tkinter:** Included with standard Python installations on Windows
- **Disk / Network:** Minimal local disk space; **internet is only needed once** during `pip install` — the app itself runs **100% offline**

---

## 6. Python Dependencies

### Third-Party Package (`requirements.txt`)

- `customtkinter>=5.2.0` _(verified with `customtkinter==6.0.0`, which automatically installs `darkdetect==0.8.0` and `packaging==26.4`)_

### Optional Packages (Not Required for Current Build)

- `pillow>=10.0.0` _(only if adding custom PNG icons to `resources/icons/`)_
- `matplotlib>=3.8.0` _(only if adding embedded chart figures later)_

### Built-In Standard Library Modules

`sqlite3`, `tkinter`, `datetime`, `json`, `csv`, `pathlib`, `logging`, `unittest`, `contextlib`, `dataclasses`, `math`, `re`, `ast`

---

## 7. Installation Commands

Open **Windows PowerShell** inside the project folder and run:

```powershell
# 1. Navigate to the project directory
cd C:\Users\PC\.gemini\antigravity\scratch\vehicle_maintenance_system

# 2. Create a virtual environment
python -m venv .venv

# 3. Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# 4. Install required dependencies
pip install -r requirements.txt
```

_(On macOS/Linux, activate the virtual environment with `source .venv/bin/activate` and use `python3` if needed.)_

**Quick dependency verification:**

```powershell
python -c "import customtkinter, sqlite3; print('Ready:', customtkinter.__version__, sqlite3.sqlite_version)"
```

---

## 8. How to Run the Application

Make sure the virtual environment (`.venv`) is activated, then run:

```powershell
# Launch the full CustomTkinter desktop GUI (auto-seeds fictional sample data once on an empty DB)
python main.py

# Optional: verify database initialization & health in headless CLI mode
python main.py --check-db

# Optional: add any missing fictional sample rows safely (never overwrites user data)
python main.py --seed-sample

# Optional: wipe current data and reload a fresh fictional sample database
python main.py --reset-sample
```

### Run Automated Tests & Syntax Verification

```powershell
# Check syntax across all Python modules
python -m compileall -q main.py gui database models services utils tests

# Execute all 35 automated unit, repository, service, sample-data, QA & GUI-flow tests
python -m unittest discover -s tests -v
```

---

## 9. Database Setup

No external database server or manual setup is required. On first startup, `DatabaseManager.initialize_database()` in [database/connection.py](database/connection.py) automatically:

1. Creates `data/maintenance.db` if it does not already exist.
2. Enables relational enforcement (`PRAGMA foreign_keys = ON`) on **every** opened connection.
3. Creates **5 normalized 3NF tables** (`vehicles`, `service_categories`, `service_providers`, `maintenance_schedules`, `maintenance_records`) and **6 performance indexes**.
4. Seeds **10 built-in default service categories** idempotently (`INSERT OR IGNORE`).
5. Generates `data/settings.json` from `resources/default_settings.json` if missing (and safely resets invalid/corrupted settings to defaults).

### Optional Manual Creation Script

A standalone SQL script matching `database/connection.py` identically is provided at [database/schema.sql](database/schema.sql). To inspect or initialize a fresh SQLite database manually with Python:

```powershell
python -c "import sqlite3, pathlib; c = sqlite3.connect('data/manual_test.db'); c.executescript(pathlib.Path('database/schema.sql').read_text(encoding='utf-8')); c.close(); print('Initialized from database/schema.sql')"
```

### Starting Fresh or Reloading Sample Data

On first launch of an empty database, `main.py` automatically seeds **fictional, clearly marked sample data** (`DEMO-*` plates, `(Sample)` workshops, `SMP-*` invoices, `[SAMPLE]` notes) **once** and records `sample_data_seeded: true` in `data/settings.json` so restarts never duplicate rows or overwrite user data.

- Use **Settings → Load Sample Data** (or `python main.py --seed-sample`) to restore any missing sample rows safely alongside your own records.
- Use **Settings → Reset to Sample Data** (or `python main.py --reset-sample`) to wipe current data and reload a clean sample dataset.
- To start completely empty, close the app and delete `data/maintenance.db` while keeping `sample_data_seeded: true` in `data/settings.json` (or delete both to re-trigger first-run auto-seeding).

---

## 10. Team Members & Academic Integrity

| #   | Name                  | Student ID | Assigned Responsibilities / Contribution                       |
| --- | --------------------- | ---------- | -------------------------------------------------------------- | --- | --- |
| 1   | Ahmed Wael Mohamed    | 2124071    | Database Layer, Models & Schema Tests                          |
| 2   | Ziad Alaa Elshenawy   | 2124393    | Business Logic, Validators, Exception Handling & Related Tests |
| 3   | Mohamed Ahmed Mohamed | 2124210    | CustomTkinter GUI, Dashboard Charts & Integration              |
| 4   | Kirolles Emil William | 2124261    | Analytics, Reports, CSV/JSON Import/Export, Documentation & QA | x   | s   |

### Acknowledgments

- **External Libraries:** `CustomTkinter` (`darkdetect`, `packaging`) — see [resources/credits.txt](resources/credits.txt).
- **Datasets:** None; all records are created dynamically by the user at runtime.
- **AI-Assisted Tools Disclosure _(IT301 Section 13)_:** `[Update before final submission to describe any AI tools used for planning, coding assistance, debugging, or documentation review.]`
  k
