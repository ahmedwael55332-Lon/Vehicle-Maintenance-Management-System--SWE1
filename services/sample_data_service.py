"""Service coordinating safe first-run sample seeding and explicit load/reset actions."""

from typing import Any

from database.seed_data import SampleDataSeeder
from services.settings_service import SettingsService


class SampleDataService:
    """Keeps sample seeding logic out of the GUI and guards existing user data."""

    def __init__(self, seeder: SampleDataSeeder, settings_service: SettingsService) -> None:
        self.seeder = seeder
        self.settings_service = settings_service

    def auto_seed_on_first_run(self) -> dict[str, Any]:
        """Seed sample data once ONLY when the app has never seeded AND the DB is empty."""
        if bool(self.settings_service.get("sample_data_seeded", False)):
            return {
                "seeded": False,
                "reason": "Sample data was already initialized previously.",
                "vehicles_added": 0,
                "providers_added": 0,
                "schedules_added": 0,
                "records_added": 0,
            }

        if not self.seeder.is_database_empty():
            # Existing real user data detected: record the flag so we never touch it later.
            self.settings_service.update({"sample_data_seeded": True})
            return {
                "seeded": False,
                "reason": "Existing database records detected; sample seeding skipped.",
                "vehicles_added": 0,
                "providers_added": 0,
                "schedules_added": 0,
                "records_added": 0,
            }

        result = self.seeder.seed_sample_data(only_if_empty=True)
        self.settings_service.update({"sample_data_seeded": True})
        return result

    def load_sample_data(self) -> dict[str, Any]:
        """Add any missing fictional sample records safely without overwriting user data."""
        result = self.seeder.seed_sample_data(only_if_empty=False)
        self.settings_service.update({"sample_data_seeded": True})
        return result

    def reset_to_sample_data(self) -> dict[str, Any]:
        """Replace all current records with a fresh fictional sample database."""
        result = self.seeder.reset_to_sample_data()
        self.settings_service.update({"sample_data_seeded": True})
        return result
