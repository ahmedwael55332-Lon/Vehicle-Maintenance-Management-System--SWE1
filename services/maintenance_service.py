"""Business logic for Maintenance Records, Service History, and atomic workflow updates."""

from database.connection import DatabaseManager
from database.record_repository import MaintenanceRecordRepository
from database.schedule_repository import ScheduleRepository
from database.vehicle_repository import VehicleRepository
from models.maintenance_record import MaintenanceRecord
from models.schedule import MaintenanceSchedule
from utils.date_helpers import add_days
from utils.exceptions import DuplicateRecordError, ValidationError
from utils.validators import validate_cost, validate_iso_date, validate_non_negative_int


class MaintenanceService:
    """Coordinates service logging, atomic odometer/schedule updates, and service history."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        record_repo: MaintenanceRecordRepository,
        vehicle_repo: VehicleRepository,
        schedule_repo: ScheduleRepository,
    ) -> None:
        self.db_manager = db_manager
        self.record_repo = record_repo
        self.vehicle_repo = vehicle_repo
        self.schedule_repo = schedule_repo

    def log_maintenance(
        self,
        vehicle_id: int,
        category_id: int,
        service_date: str,
        odometer_at_service: int | str,
        cost: float | int | str,
        description: str,
        provider_id: int | None = None,
        schedule_id: int | None = None,
        invoice_ref: str | None = None,
        notes: str | None = None,
        allow_duplicate: bool = False,
        auto_renew_schedule: bool = True,
    ) -> dict[str, object]:
        """Atomically record a completed service, update odometer, and fulfill linked schedules."""
        vehicle = self.vehicle_repo.get_by_id(vehicle_id)
        valid_date = validate_iso_date(service_date, "Service date", allow_future=False)
        valid_odometer = validate_non_negative_int(odometer_at_service, "Odometer at service")
        valid_cost = validate_cost(cost, "Service cost")

        # Validate chronological odometer progression against existing service history.
        self._check_odometer_timeline(vehicle_id, valid_date, valid_odometer)

        if not allow_duplicate:
            duplicate = self.record_repo.find_potential_duplicate(
                vehicle_id, category_id, valid_date, valid_odometer, valid_cost
            )
            if duplicate is not None:
                raise DuplicateRecordError(
                    "An identical maintenance record (same vehicle, category, date, odometer, and cost) "
                    "already exists. Confirm if you intend to log a separate service."
                )

        linked_schedule: MaintenanceSchedule | None = None
        if schedule_id is not None:
            linked_schedule = self.schedule_repo.get_by_id(schedule_id)
            if linked_schedule.vehicle_id != vehicle_id:
                raise ValidationError("Selected schedule does not belong to the chosen vehicle.")
            if linked_schedule.schedule_status != "Pending":
                raise ValidationError(
                    f"Cannot fulfill a schedule whose status is '{linked_schedule.schedule_status}'."
                )

        record = MaintenanceRecord(
            vehicle_id=vehicle_id,
            category_id=category_id,
            provider_id=provider_id,
            schedule_id=schedule_id,
            service_date=valid_date,
            odometer_at_service=valid_odometer,
            cost=valid_cost,
            description=description,
            invoice_ref=invoice_ref,
            notes=notes,
        )

        next_schedule: MaintenanceSchedule | None = None
        odometer_updated = False

        with self.db_manager.transaction() as conn:
            saved_record = self.record_repo.create(record, conn=conn)

            if valid_odometer > vehicle.current_odometer:
                self.vehicle_repo.update_odometer(vehicle_id, valid_odometer, conn=conn)
                odometer_updated = True

            if linked_schedule is not None:
                self.schedule_repo.update_status(linked_schedule.schedule_id, "Completed", conn=conn)
                if auto_renew_schedule and (
                    linked_schedule.recurrence_interval_days
                    or linked_schedule.recurrence_interval_km
                ):
                    next_due_date = (
                        add_days(valid_date, linked_schedule.recurrence_interval_days)
                        if linked_schedule.recurrence_interval_days
                        else None
                    )
                    next_due_km = (
                        valid_odometer + linked_schedule.recurrence_interval_km
                        if linked_schedule.recurrence_interval_km
                        else None
                    )
                    renewal = MaintenanceSchedule(
                        vehicle_id=vehicle_id,
                        category_id=linked_schedule.category_id,
                        provider_id=linked_schedule.provider_id or provider_id,
                        title=linked_schedule.title,
                        due_date=next_due_date,
                        due_odometer=next_due_km,
                        recurrence_interval_days=linked_schedule.recurrence_interval_days,
                        recurrence_interval_km=linked_schedule.recurrence_interval_km,
                        schedule_status="Pending",
                        notes=linked_schedule.notes,
                    )
                    next_schedule = self.schedule_repo.create(renewal, conn=conn)

        return {
            "record": saved_record,
            "odometer_updated": odometer_updated,
            "renewed_schedule": next_schedule,
        }

    def prepare_form_from_schedule(self, schedule_id: int) -> dict[str, object]:
        """Return pre-filled form values for converting a Pending schedule into a record."""
        schedule = self.schedule_repo.get_by_id(schedule_id)
        if schedule.schedule_status != "Pending":
            raise ValidationError(
                f"Only Pending schedules can be converted to service records "
                f"(current status: '{schedule.schedule_status}')."
            )
        vehicle = self.vehicle_repo.get_by_id(schedule.vehicle_id)
        return {
            "vehicle_id": schedule.vehicle_id,
            "category_id": schedule.category_id,
            "provider_id": schedule.provider_id,
            "schedule_id": schedule.schedule_id,
            "odometer_at_service": vehicle.current_odometer,
            "description": schedule.title,
            "notes": schedule.notes or "",
        }

    def get_record(self, record_id: int) -> MaintenanceRecord:
        return self.record_repo.get_by_id(record_id)

    def list_records(self, limit: int | None = None) -> list[MaintenanceRecord]:
        return self.record_repo.get_all(limit=limit)

    def filter_records(
        self,
        vehicle_id: int | None = None,
        category_id: int | None = None,
        provider_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_cost: float | str | None = None,
        max_cost: float | str | None = None,
        keyword: str = "",
        newest_first: bool = True,
    ) -> list[MaintenanceRecord]:
        return self.record_repo.filter_records(
            vehicle_id=vehicle_id,
            category_id=category_id,
            provider_id=provider_id,
            start_date=start_date,
            end_date=end_date,
            min_cost=min_cost,
            max_cost=max_cost,
            keyword=keyword,
            newest_first=newest_first,
        )

    def update_record(
        self,
        record_id: int,
        vehicle_id: int,
        category_id: int,
        service_date: str,
        odometer_at_service: int | str,
        cost: float | int | str,
        description: str,
        provider_id: int | None = None,
        schedule_id: int | None = None,
        invoice_ref: str | None = None,
        notes: str | None = None,
    ) -> MaintenanceRecord:
        """Validate and update an existing service record."""
        valid_date = validate_iso_date(service_date, "Service date", allow_future=False)
        valid_odometer = validate_non_negative_int(odometer_at_service, "Odometer at service")
        if schedule_id is not None:
            linked = self.schedule_repo.get_by_id(schedule_id)
            if linked.vehicle_id != vehicle_id:
                raise ValidationError(
                    "Cannot reassign a service record linked to a schedule from another vehicle."
                )
        self._check_odometer_timeline(vehicle_id, valid_date, valid_odometer, exclude_record_id=record_id)

        record = MaintenanceRecord(
            record_id=record_id,
            vehicle_id=vehicle_id,
            category_id=category_id,
            provider_id=provider_id,
            schedule_id=schedule_id,
            service_date=valid_date,
            odometer_at_service=valid_odometer,
            cost=cost,  # type: ignore[arg-type]
            description=description,
            invoice_ref=invoice_ref,
            notes=notes,
        )
        return self.record_repo.update(record)

    def delete_record(self, record_id: int) -> None:
        self.record_repo.delete(record_id)

    def get_vehicle_history(
        self,
        vehicle_id: int,
        newest_first: bool = True,
    ) -> list[MaintenanceRecord]:
        self.vehicle_repo.get_by_id(vehicle_id)
        return self.record_repo.get_vehicle_history(vehicle_id, newest_first=newest_first)

    def get_vehicle_history_summary(self, vehicle_id: int) -> dict[str, object]:
        self.vehicle_repo.get_by_id(vehicle_id)
        return self.record_repo.get_vehicle_history_summary(vehicle_id)

    def _check_odometer_timeline(
        self,
        vehicle_id: int,
        service_date: str,
        odometer: int,
        exclude_record_id: int | None = None,
    ) -> None:
        """Ensure a service odometer does not contradict earlier or later historical entries."""
        history = self.record_repo.get_vehicle_history(vehicle_id, newest_first=False)
        for existing in history:
            if exclude_record_id is not None and existing.record_id == exclude_record_id:
                continue
            if existing.service_date < service_date and odometer < existing.odometer_at_service:
                raise ValidationError(
                    f"Odometer ({odometer:,}) is lower than an earlier service on "
                    f"{existing.service_date} ({existing.odometer_at_service:,})."
                )
            if existing.service_date > service_date and odometer > existing.odometer_at_service:
                raise ValidationError(
                    f"Odometer ({odometer:,}) is higher than a later service on "
                    f"{existing.service_date} ({existing.odometer_at_service:,})."
                )
