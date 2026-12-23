"""Entry point for the Vehicle Maintenance Management System (IT301).

Wires the SQLite DatabaseManager, repositories, OOP business-logic services,
and launches the CustomTkinter desktop GUI.

Pass `--check-db` to verify database initialization in headless CLI mode.
"""

import sys

from database.category_repository import CategoryRepository
from database.connection import DatabaseManager
from database.provider_repository import ProviderRepository
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.seed_data import SampleDataSeeder
from database.vehicle_repository import VehicleRepository
from services.lookup_service import LookupService
from services.maintenance_service import MaintenanceService
from services.report_service import ReportService
from services.sample_data_service import SampleDataService
from services.schedule_service import ScheduleService
from services.settings_service import SettingsService
from services.vehicle_service import VehicleService
from utils.exceptions import AppError
from utils.logger import get_logger


def build_services():
    """Initialize SQLite and construct all wired repository and service instances."""
    db_manager = DatabaseManager()
    db_manager.initialize_database()

    settings_service = SettingsService()
    vehicle_repo = VehicleRepository(db_manager)
    category_repo = CategoryRepository(db_manager)
    provider_repo = ProviderRepository(db_manager)
    schedule_repo = ScheduleRepository(db_manager)
    record_repo = MaintenanceRecordRepository(db_manager)

    lookup_service = LookupService(category_repo, provider_repo)
    vehicle_service = VehicleService(vehicle_repo)
    schedule_service = ScheduleService(schedule_repo, vehicle_repo)
    maintenance_service = MaintenanceService(
        db_manager, record_repo, vehicle_repo, schedule_repo
    )
    report_service = ReportService(vehicle_repo, record_repo, schedule_service)
    sample_data_service = SampleDataService(SampleDataSeeder(db_manager), settings_service)

    return {
        "db_manager": db_manager,
        "settings_service": settings_service,
        "lookup_service": lookup_service,
        "vehicle_service": vehicle_service,
        "schedule_service": schedule_service,
        "maintenance_service": maintenance_service,
        "report_service": report_service,
        "sample_data_service": sample_data_service,
        "record_repo": record_repo,
    }


def run_db_check(db_manager: DatabaseManager, settings_service: SettingsService) -> int:
    """Print a concise database and settings health report without launching the GUI."""
    settings = settings_service.get_all()
    status = db_manager.check_connection()
    print("=" * 60)
    print(settings["app_name"])
    print("=" * 60)
    print("Status: Database initialized and connection verified.")
    print(f"Database file:       {status['db_path']}")
    print(f"SQLite version:      {status['sqlite_version']}")
    print(f"Foreign keys active: {status['foreign_keys_enabled']}")
    print(f"Tables ({len(status['tables'])}):          {', '.join(status['tables'])}")
    print(f"Indexes ({len(status['indexes'])}):         {', '.join(status['indexes'])}")
    print(f"Seeded categories:   {status['default_categories_count']}")
    return 0


def main() -> int:
    """Launch the desktop GUI (supports `--check-db`, `--seed-sample`, and `--reset-sample`)."""
    logger = get_logger()
    try:
        deps = build_services()
        args = sys.argv[1:]
        if "--check-db" in args:
            return run_db_check(deps["db_manager"], deps["settings_service"])
        if "--reset-sample" in args:
            result = deps["sample_data_service"].reset_to_sample_data()
            print(
                f"Database reset to sample data: {result['vehicles_added']} vehicles, "
                f"{result['providers_added']} providers, {result['schedules_added']} schedules, "
                f"{result['records_added']} records."
            )
            return 0
        if "--seed-sample" in args:
            result = deps["sample_data_service"].load_sample_data()
            print(
                f"Sample data loaded (idempotent): +{result['vehicles_added']} vehicles, "
                f"+{result['providers_added']} providers, +{result['schedules_added']} schedules, "
                f"+{result['records_added']} records."
            )
            return 0

        # Auto-seed once on first run if database is completely empty (never overwrites user data).
        deps["sample_data_service"].auto_seed_on_first_run()

        from gui.app import VehicleMaintenanceApp

        app = VehicleMaintenanceApp(
            settings_service=deps["settings_service"],
            lookup_service=deps["lookup_service"],
            vehicle_service=deps["vehicle_service"],
            schedule_service=deps["schedule_service"],
            maintenance_service=deps["maintenance_service"],
            report_service=deps["report_service"],
            sample_data_service=deps["sample_data_service"],
        )
        app.mainloop()
        return 0
    except AppError as exc:
        logger.error("Application startup failed: %s", exc)
        print(f"Startup Error: {exc}")
        return 1
    except Exception as exc:  # pragma: no cover - final safety net
        logger.exception("Unexpected startup failure: %s", exc)
        print("An unexpected error occurred during startup. Check data/app.log for details.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
