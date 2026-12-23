# Oral Defense & Individual Discussion Prep Guide
## Vehicle Maintenance Management System (IT301)

> **How to use this guide:** Every group member (2–3 students) is evaluated individually on the **entire** system (worth 2 individual marks, plus the instructor warns that members who cannot explain the implementation may receive different grades from teammates). Practice answering each question **aloud in 2–4 concise sentences**, starting from the *Beginner* level and moving up to *Advanced*.

---

## 1. Python Fundamentals

- **Q1 *(Beginner)*: Why did you choose Python for this project?**  
  **A:** Python offers clean, readable syntax, rapid desktop development with `CustomTkinter`, built-in `sqlite3`, `json`, `csv`, `datetime`, and `unittest` modules, and strong support for Object-Oriented Programming—allowing us to build a complete, offline desktop application with only **one** third-party package (`customtkinter`).
- **Q2 *(Intermediate)*: Why does every folder contain an `__init__.py` file?**  
  **A:** It marks each directory (`gui/`, `services/`, `database/`, `models/`, `utils/`, `tests/`) as a Python package so modules can import cleanly across folders (for example, `from services.vehicle_service import VehicleService`).
- **Q3 *(Advanced)*: Explain `if __name__ == "__main__":` in `main.py`.**  
  **A:** It ensures `main()` runs **only** when `main.py` is executed directly (`python main.py`), not if another module or test script imports `build_services()` from it. We also check `sys.argv[1:]` for `--check-db` so the same entry point supports headless database verification.

---

## 2. Variables and Data Types

- **Q4 *(Beginner)*: Give examples of the main Python data types used in your project.**  
  **A:** `int` (odometer readings, years, primary keys, recurrence intervals), `float` (service costs and expense totals), `bool` (`is_default`, `allow_odometer_decrease`, `auto_renew_schedule`), `str` (plate numbers, descriptions, ISO dates), `None` (optional `vin`, `provider_id`, `schedule_id`), and `datetime.date` objects (parsed in `utils/date_helpers.py`).
- **Q5 *(Intermediate)*: Why do you store `None` instead of `""` (empty string) for optional fields like `vin`?**  
  **A:** In `utils/string_helpers.py`, `normalize_optional_text()` converts blank strings to `None` (SQL `NULL`). In SQLite, `UNIQUE` allows **multiple `NULL` values**, whereas two vehicles with `""` would collide and fail with a duplicate error.
- **Q6 *(Advanced)*: Why did `validate_cost()` and `validate_non_negative_int()` explicitly reject `bool`, `"nan"`, and `"inf"`?**  
  **A:** During our QA audit (`tests/test_qa_audit.py`), we discovered two classic Python subtleties: `bool` is a subclass of `int` (so `True` passes `int(True)` as `1`), and `float("nan") < 0` or `float("inf") < 0` both return `False`. Adding `isinstance(value, bool)` and `math.isfinite(amount)` closed both bugs in `utils/validators.py`.

---

## 3. Lists, Tuples, Sets, and Dictionaries

- **Q7 *(Beginner)*: Where do you use Lists in the application?**  
  **A:** Lists hold ordered, mutable query results and dynamic UI data—for example, filtered vehicles, sorted schedules, prioritized dashboard alerts, chronological service histories, report line buffers (`lines: list[str]`), and projected recurring milestones.
- **Q8 *(Intermediate)*: Where do you use Tuples, and why not Lists there?**  
  **A:** Tuples represent **fixed, immutable** collections that should never be accidentally mutated at runtime: `FUEL_TYPES`, `VEHICLE_STATUSES`, `SCHEDULE_STATUSES`, `URGENCY_ORDER`, `NAV_ITEMS` (sidebar menu in `gui/app.py`), `DEFAULT_SERVICE_CATEGORIES` (seed rows in `database/connection.py`), CSV headers, and `(step, due_date, due_km)` milestone tuples.
- **Q9 *(Intermediate)*: Where do you use Sets meaningfully?**  
  **A:** In `ReportService.get_category_coverage()` (`services/report_service.py`), we convert scheduled and completed category names into Python `set`s to compute `scheduled - completed` (tasks scheduled but never completed yet) and `scheduled & completed` (overlap). We also use sets in `get_vehicle_history_summary()` for unique serviced categories and in `validators.py` for fast `in` membership checks.
- **Q10 *(Advanced)*: Give three distinct ways you use Dictionaries and why they fit.**  
  **A:** (1) **Mappings / Lookups:** `URGENCY_PRIORITY` maps status names to sort ranks (`0..4`), and GUI forms map display labels (`"ABC-123 - 2022 Toyota Corolla"`) to `vehicle_id`. (2) **Aggregations:** `get_expenses_by_category()` and `get_expenses_by_month()` return `{category: total}` and `{"YYYY-MM": total}`. (3) **Structured Payloads & Config:** Dashboard KPI summaries, `group_vehicles_by_prefix()`, `prepare_form_from_schedule()`, and `settings.json` preferences.

---

## 4. Functions and Loops

- **Q11 *(Beginner)*: Why did you put validation and string helpers in separate reusable functions instead of inside each GUI form?**  
  **A:** So every layer (GUI, services, repositories, and tests) shares one exact definition of valid plates, dates, costs, and previews. That eliminates copy-paste bugs and follows the DRY (*Don't Repeat Yourself*) principle.
- **Q12 *(Intermediate)*: Where do you use `for` loops?**  
  **A:** Throughout core logic: iterating over schedules to compute urgency (`ScheduleService.list_schedules()`), scanning historical logs to detect contradictory odometer readings (`MaintenanceService._check_odometer_timeline()`), grouping vehicles by plate prefix (`VehicleService.group_vehicles_by_prefix()`), populating `DataTable` rows, and writing CSV rows.
- **Q13 *(Advanced)*: Show two real places where you used a `while` loop (not filler code).**  
  **A:**
  1. `ScheduleService.project_recurring_milestones()` (`services/schedule_service.py`) uses `while step <= max_occurrences:` to iteratively add `recurrence_interval_days` and `recurrence_interval_km` forward from the current target date/mileage.
  2. `resolve_non_conflicting_path()` (`utils/file_manager.py`) uses `while candidate.exists():` to append `_1`, `_2`, ... until finding an unused export filename when `overwrite=False`.

---

## 5. Object-Oriented Programming

- **Q14 *(Beginner)*: Which main classes did you design, and what does each do?**  
  **A:**
  - **Models (`models/`):** 5 `@dataclass` entities (`Vehicle`, `ServiceCategory`, `ServiceProvider`, `MaintenanceSchedule`, `MaintenanceRecord`).
  - **Database (`database/`):** `DatabaseManager` + 5 Repository classes (`VehicleRepository`, `CategoryRepository`, `ProviderRepository`, `ScheduleRepository`, `MaintenanceRecordRepository`).
  - **Services (`services/`):** 6 Service classes (`VehicleService`, `MaintenanceService`, `ScheduleService`, `ReportService`, `LookupService`, `SettingsService`).
  - **GUI (`gui/`):** `VehicleMaintenanceApp` (inherits `ctk.CTk`), 8 view classes (inherit `ctk.CTkFrame`), and reusable widgets (`DataTable`, `StatCard`, `SearchBar`, `BaseModalDialog`).
  - **Exceptions (`utils/exceptions.py`):** Custom inheritance tree rooted at `AppError`.
- **Q15 *(Intermediate)*: Explain `@classmethod def from_row(cls, row)` and `@property` in `models/vehicle.py`.**  
  **A:** `from_row()` is a factory method converting a raw `sqlite3.Row` into a strongly typed `Vehicle` object so upper layers never index raw database column positions. `@property` methods like `display_name` and `plate_prefix` compute derived values cleanly as attributes without storing duplicate columns in SQLite.
- **Q16 *(Advanced)*: How does your exception class hierarchy demonstrate inheritance?**  
  **A:** `ValidationError`, `DuplicateRecordError`, `ConstraintError`, `NotFoundError`, `DatabaseError`, and `FileOperationError` all inherit from `AppError(Exception)` in `utils/exceptions.py`. GUI dialogs catch `except AppError as exc:` in one clean block for expected domain errors, while truly unexpected crashes fall through to the global handler and log to `data/app.log`.

---

## 6. Exception Handling

- **Q17 *(Beginner)*: What happens if a user types `"abc"` into the Cost field and clicks Save?**  
  **A:** `validate_cost()` catches `ValueError` during `float("abc")` inside a `try/except` block and raises a friendly `ValidationError("Cost must be a valid number (e.g., 75.50).")`. The form catches it, displays a clear error dialog, **keeps the user's other entered fields intact**, and never writes bad data or crashes.
- **Q18 *(Intermediate)*: What happens if a database operation fails mid-way (for example, when logging a service that also updates the odometer)?**  
  **A:** `DatabaseManager.transaction()` in `database/connection.py` yields a connection, calls `conn.commit()` if everything succeeds, runs `conn.rollback()` inside `except Exception:` if anything fails, and always calls `conn.close()` in `finally:`. So either **all** steps save or **none** do.
- **Q19 *(Advanced)*: How do you handle completely unexpected runtime errors inside CustomTkinter button callbacks?**  
  **A:** `VehicleMaintenanceApp` overrides `self.report_callback_exception = self._handle_callback_exception` (`gui/app.py`). It logs the full Python traceback to `data/app.log` (for developers) while showing a polite, non-technical error dialog to the user—avoiding silent failures or ugly console tracebacks.

---

## 7. File Handling

- **Q20 *(Beginner)*: Which external files does your application read and write?**  
  **A:**
  - **Read & Write:** `data/settings.json` (runtime preferences) and `resources/default_settings.json` (read-only defaults template).
  - **Write (and helper read):** User-exported **CSV** and **TXT** reports via native Save dialogs (`utils/file_manager.py`).
  - **Append Write:** Diagnostic logs in `data/app.log` (`utils/logger.py`).
  - **SQLite File:** `data/maintenance.db` (plus standalone `database/schema.sql`).
- **Q21 *(Intermediate)*: Why do you use `with open(...) as file:` and `encoding="utf-8"`?**  
  **A:** The `with` context manager guarantees the file handle is closed automatically even if an exception occurs while reading or writing. Explicit `encoding="utf-8"` prevents Windows default-encoding errors with currency symbols or international characters, and `newline=""` avoids blank extra rows in Python's `csv.writer`.
- **Q22 *(Advanced)*: What happens if someone manually corrupts `data/settings.json` or puts `"due_soon_days": -50` inside it?**  
  **A:** `load_settings()` catches `json.JSONDecodeError`/`OSError` and restores `default_settings.json`. Even if the JSON syntax is valid, `SettingsService.__init__()` runs `_validate_settings()` and resets invalid types or ranges back to safe defaults automatically—fixing a real bug we caught during QA testing.

---

## 8. SQLite and SQL

- **Q23 *(Beginner)*: Why did you choose SQLite instead of MySQL?**  
  **A:** Our system is a single-user local desktop app. SQLite runs directly inside Python's standard library using one portable file (`data/maintenance.db`)—requiring zero server installation, zero credentials, and zero setup on the instructor's computer.
- **Q24 *(Intermediate)*: What are parameterized SQL queries, and why are they mandatory?**  
  **A:** Instead of concatenating user text into SQL strings (`f"... WHERE plate = '{text}'"`), we pass `?` placeholders and a separate parameter tuple: `conn.execute("SELECT * FROM vehicles WHERE plate_number = ?", (plate,))`. SQLite treats user input strictly as **data**, never as SQL syntax—preventing **SQL injection** (tested with `' OR '1'='1`).
- **Q25 *(Advanced)*: Why do you run `PRAGMA foreign_keys = ON;` on every connection, and why did you create 6 indexes?**  
  **A:** SQLite disables foreign-key enforcement by default on every new connection for backward compatibility, so `DatabaseManager.get_connection()` enables it explicitly every time. The 6 indexes (`status`, `(vehicle_id, schedule_status, due_date)`, `due_date`, `(vehicle_id, service_date)`, `category_id`, `service_date`) speed up joins, dashboard alert scans, vehicle history ordering, and date-range expense reports.

---

## 9. CRUD Operations

- **Q26 *(Beginner)*: Where are Create, Read, Update, and Delete implemented?**  
  **A:** Every entity has its own repository class in `database/`: `vehicle_repository.py`, `category_repository.py`, `provider_repository.py`, `schedule_repository.py`, and `record_repository.py`.
- **Q27 *(Intermediate)*: How do your `filter_records()` and `search()` methods work when a user fills only some filter boxes?**  
  **A:** `_build_filter_clause()` in `database/record_repository.py` starts with empty `conditions` and `params` lists and appends parameterized SQL snippets only for the filters actually provided (vehicle, category, date range, cost range, keyword). Then it joins them with `" AND "` safely.
- **Q28 *(Advanced)*: Walk through what happens when the user deletes a non-existent ID or a vehicle with service history.**  
  **A:** `VehicleRepository.delete()` first checks existence via `get_by_id()` (raising `NotFoundError` rather than silently succeeding with `rowcount == 0`). Then SQLite executes `DELETE FROM vehicles WHERE vehicle_id = ?`. Because `maintenance_records.vehicle_id` uses `ON DELETE RESTRICT`, SQLite throws `IntegrityError`, which `_translate_integrity_error()` turns into `ConstraintError` explaining to mark the vehicle `Inactive` or `Sold` instead.

---

## 10. Database Relationships

- **Q29 *(Beginner)*: List the 5 tables in your database.**  
  **A:** `vehicles`, `service_categories`, `service_providers`, `maintenance_schedules`, and `maintenance_records`.
- **Q30 *(Intermediate)*: Explain the difference between `ON DELETE RESTRICT`, `ON DELETE CASCADE`, and `ON DELETE SET NULL` in your schema.**  
  **A:**
  - **`RESTRICT`:** Used on `maintenance_records.vehicle_id` and `category_id` (both child tables) so deleting a vehicle with history or a category in use is blocked to protect audit/financial integrity.
  - **`CASCADE`:** Used on `maintenance_schedules.vehicle_id` so deleting an unused vehicle (no service logs) cleans up its pending schedules automatically.
  - **`SET NULL`:** Used on `provider_id` and `maintenance_records.schedule_id` so deleting a workshop or schedule never destroys completed service history.
- **Q31 *(Advanced)*: How do you enforce a strict optional one-to-one (`0..1 : 0..1`) relationship between `maintenance_schedules` and `maintenance_records`?**  
  **A:** `maintenance_records.schedule_id` is a **nullable `UNIQUE` foreign key** referencing `maintenance_schedules(schedule_id)`. Nullable allows unscheduled repairs (multiple `NULL`s are permitted by SQLite); `UNIQUE` prevents two separate maintenance records from accidentally fulfilling the same scheduled task.

---

## 11. CustomTkinter & GUI

- **Q32 *(Beginner)*: Why did you choose CustomTkinter over plain Tkinter?**  
  **A:** CustomTkinter builds on standard Tkinter while offering modern rounded widgets, clean spacing, built-in **Light / Dark / System** appearance modes, and cohesive styling (`gui/theme.py`)—while remaining lightweight and easy to install.
- **Q33 *(Intermediate)*: Why did you wrap `ttk.Treeview` inside `gui/components/data_table.py`?**  
  **A:** CustomTkinter doesn't include a built-in multi-column data table widget. Wrapping `ttk.Treeview` inside our reusable `DataTable` class gave all 8 views consistent Light/Dark styling, scrollbars, row payload storage (`_row_payloads`), semantic status colors (`Overdue`, `Due Soon`, `Up to Date`), double-click editing, and empty-state messages.
- **Q34 *(Advanced)*: How does editing or deleting a record in one screen immediately update the Dashboard and sidebar badge?**  
  **A:** Every successful write calls `app.notify_data_changed()` (`gui/app.py`), which asks `ReportService.get_dashboard_summary()` for fresh live counts from SQLite, updates the sidebar badge text/color, and invokes `.refresh()` on the active view. Switching views via `show_view()` also calls `.refresh()` so no screen ever shows stale data.

---

## 12. System Architecture

- **Q35 *(Beginner)*: Name the 4 layers of your system architecture.**  
  **A:** Presentation Layer (`gui/`), Business Logic Layer (`services/`), Data Access Layer (`database/`), and Local Persistence Layer (`data/` + exported files), supported by shared `models/` and `utils/`.
- **Q36 *(Intermediate)*: Why shouldn't GUI button handlers run SQL queries directly?**  
  **A:** Mixing SQL into UI code creates tight coupling ("spaghetti code"), makes business logic impossible to test without opening windows, duplicates validation, and makes team collaboration painful. Our strict separation lets us run **31 automated tests** cleanly and is even enforced by `test_oop_layer_isolation_in_gui()` using Python's `ast` module.
- **Q37 *(Advanced)*: Explain the Composition Root pattern used in `main.py`.**  
  **A:** `build_services()` constructs `DatabaseManager`, all 5 repositories, and all 6 services in one place and passes (injects) the services into `VehicleMaintenanceApp`. Views never instantiate their own DB connections, which makes testing with temporary isolated databases effortless.

---

## 13. Project Features

- **Q38 *(Beginner)*: Walk through the main user workflow from start to finish.**  
  **A:** Add a vehicle → schedule a preventive task (e.g., oil change due by date/mileage, optionally recurring) → Dashboard & Scheduling flag it automatically when *Due Soon* or *Overdue* → click *Mark Completed* to open the pre-filled Maintenance form → saving logs the record, bumps the odometer, completes the schedule, and auto-creates the next recurring task → Service History, Expenses, and Reports update instantly.
- **Q39 *(Intermediate)*: How does `ScheduleService.evaluate_urgency()` handle dual-trigger schedules (both date and mileage)?**  
  **A:** It checks `due_date` against today (`days_until()`) and `due_odometer` against `vehicles.current_odometer` independently. If **either** trigger is negative, the task is `Overdue`; otherwise if **either** is within the user's configured `due_soon_days` / `due_soon_km` threshold, it is `Due Soon`; otherwise it is `Up to Date`.
- **Q40 *(Advanced)*: Why did `MaintenanceService._check_odometer_timeline()` check both earlier and later records?**  
  **A:** Users sometimes log past receipts out of chronological order. Checking existing history ensures a service dated *earlier* cannot have a higher odometer than a *later* service (and vice versa), preventing contradictory mileage histories.

---

## 14. Testing and Debugging

- **Q41 *(Beginner)*: How did you test your project?**  
  **A:** With `compileall` (syntax), `python main.py --check-db` (DB health), and **31 automated `unittest` tests** across 6 files covering database schema/parity, validators, repositories, services, 14-step end-to-end GUI workflows, and QA regression/AST checks.
- **Q42 *(Intermediate)*: Tell me about a real bug you discovered during testing and how you fixed it.**  
  **A:** Three strong examples: (1) `validate_cost("nan")` and `validate_cost("inf")` bypassed `< 0` until we added `math.isfinite()`. (2) Punctuation-only plates like `"---"` passed length checks until we checked `any(ch.isalnum())`. (3) Changing Report Type after generating a report left stale export data until we added `_on_report_option_change()`.
- **Q43 *(Advanced)*: How do you test database operations without polluting the real `data/maintenance.db`?**  
  **A:** Every test class uses `tempfile.TemporaryDirectory()` in `setUp()` to create a brand-new isolated SQLite file, initializes it via `DatabaseManager`, runs assertions, and deletes the temporary folder automatically in `tearDown()`.

---

## 15. Important Design Decisions

- **Q44 *(Beginner)*: Why isn't there a separate `expenses` or `service_history` table?**  
  **A:** Because every expense belongs to a completed service in `maintenance_records`, and service history is simply that table filtered by `vehicle_id` and sorted chronologically. Avoiding duplicate tables creates a **single source of truth** so totals never go out of sync.
- **Q45 *(Intermediate)*: Why isn't `Overdue` or `Due Soon` stored in `maintenance_schedules`?**  
  **A:** Because urgency depends on *today's date* and the vehicle's *current odometer*. Storing it would instantly go stale overnight or after an odometer update; computing it dynamically keeps alerts 100% accurate at all times.
- **Q46 *(Advanced)*: What are the project's honest limitations and how would you extend it next?**  
  **A:** Single-user local desktop scope (no concurrent network access), in-app alerts only (no SMS/email), canonical internal distance unit (`km`/`mi` toggle changes labels without converting past integers), CSV/TXT exports only, and `REAL` currency storage rounded to 2 decimals rather than integer cents/`Decimal`. Next extensions: embedded `matplotlib` charts, styled PDF invoices, automatic unit conversion, per-vehicle budgets, and DB backup/restore.

---

### Quick Live-Modification Readiness Tips (Section 13.5 of IT301 Guidelines)
During the oral defense, the instructor may ask you to **make a small live tweak**. Know where to go in seconds:
- Change default seed categories → `database/connection.py` (`DEFAULT_SERVICE_CATEGORIES`) **and** `database/schema.sql`.
- Change default alert threshold (`14d / 500km`) → `resources/default_settings.json` (or live in **Settings** screen!).
- Adjust table column widths or status badge colors → `gui/theme.py` (`ROW_STATUS_COLORS`) or the specific view's `columns=(...)` tuple.
- Add a new validation rule → `utils/validators.py` (automatically picked up across services, repos, and forms).
