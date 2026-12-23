"""Business logic for Preventive Maintenance Scheduling and Urgency Alerts."""

from datetime import date

from database.schedule_repository import ScheduleRepository
from database.vehicle_repository import VehicleRepository
from models.schedule import MaintenanceSchedule
from utils.date_helpers import add_days, days_until
from utils.exceptions import ValidationError

# Immutable tuple defining urgency display ordering (most urgent first).
URGENCY_ORDER: tuple[str, ...] = ("Overdue", "Due Soon", "Up to Date", "Completed", "Cancelled")
URGENCY_PRIORITY: dict[str, int] = {label: index for index, label in enumerate(URGENCY_ORDER)}


class ScheduleService:
    """Evaluates maintenance due status, manages schedules, and projects recurring tasks."""

    def __init__(
        self,
        schedule_repo: ScheduleRepository,
        vehicle_repo: VehicleRepository,
    ) -> None:
        self.schedule_repo = schedule_repo
        self.vehicle_repo = vehicle_repo

    def evaluate_urgency(
        self,
        schedule: MaintenanceSchedule,
        due_soon_days: int = 14,
        due_soon_km: int = 500,
        reference_date: date | None = None,
    ) -> str:
        """Classify a schedule as Overdue, Due Soon, Up to Date, Completed, or Cancelled."""
        if schedule.schedule_status == "Completed":
            return "Completed"
        if schedule.schedule_status == "Cancelled":
            return "Cancelled"

        is_overdue = False
        is_due_soon = False

        if schedule.due_date is not None:
            remaining_days = days_until(schedule.due_date, reference=reference_date)
            if remaining_days < 0:
                is_overdue = True
            elif remaining_days <= due_soon_days:
                is_due_soon = True

        if schedule.due_odometer is not None and schedule.vehicle_odometer is not None:
            remaining_km = schedule.due_odometer - schedule.vehicle_odometer
            if remaining_km < 0:
                is_overdue = True
            elif remaining_km <= due_soon_km:
                is_due_soon = True

        if is_overdue:
            return "Overdue"
        if is_due_soon:
            return "Due Soon"
        return "Up to Date"

    def create_schedule(
        self,
        vehicle_id: int,
        category_id: int,
        title: str,
        provider_id: int | None = None,
        due_date: str | None = None,
        due_odometer: int | str | None = None,
        recurrence_interval_days: int | str | None = None,
        recurrence_interval_km: int | str | None = None,
        notes: str | None = None,
    ) -> MaintenanceSchedule:
        """Validate vehicle existence and create a new Pending maintenance schedule."""
        self.vehicle_repo.get_by_id(vehicle_id)
        schedule = MaintenanceSchedule(
            vehicle_id=vehicle_id,
            category_id=category_id,
            provider_id=provider_id,
            title=title,
            due_date=due_date,
            due_odometer=due_odometer,  # type: ignore[arg-type]
            recurrence_interval_days=recurrence_interval_days,  # type: ignore[arg-type]
            recurrence_interval_km=recurrence_interval_km,  # type: ignore[arg-type]
            schedule_status="Pending",
            notes=notes,
        )
        created = self.schedule_repo.create(schedule)
        created.urgency_status = self.evaluate_urgency(created)
        return created

    def get_schedule(
        self,
        schedule_id: int,
        due_soon_days: int = 14,
        due_soon_km: int = 500,
    ) -> MaintenanceSchedule:
        schedule = self.schedule_repo.get_by_id(schedule_id)
        schedule.urgency_status = self.evaluate_urgency(schedule, due_soon_days, due_soon_km)
        return schedule

    def list_schedules(
        self,
        vehicle_id: int | None = None,
        category_id: int | None = None,
        schedule_status: str | None = None,
        urgency_filter: str | None = None,
        keyword: str = "",
        due_soon_days: int = 14,
        due_soon_km: int = 500,
        reference_date: date | None = None,
    ) -> list[MaintenanceSchedule]:
        """Return filtered schedules annotated and sorted by urgency priority."""
        items = self.schedule_repo.filter_schedules(
            vehicle_id=vehicle_id,
            category_id=category_id,
            schedule_status=schedule_status,
            keyword=keyword,
        )

        evaluated: list[MaintenanceSchedule] = []
        filter_norm = (urgency_filter or "").strip()
        for schedule in items:
            urgency = self.evaluate_urgency(schedule, due_soon_days, due_soon_km, reference_date)
            schedule.urgency_status = urgency
            if filter_norm and filter_norm.lower() != "all" and urgency != filter_norm:
                continue
            evaluated.append(schedule)

        evaluated.sort(
            key=lambda s: (
                URGENCY_PRIORITY.get(s.urgency_status or "Up to Date", 99),
                s.due_date or "9999-12-31",
                s.due_odometer if s.due_odometer is not None else 10**9,
            )
        )
        return evaluated

    def update_schedule(
        self,
        schedule_id: int,
        vehicle_id: int,
        category_id: int,
        title: str,
        provider_id: int | None = None,
        due_date: str | None = None,
        due_odometer: int | str | None = None,
        recurrence_interval_days: int | str | None = None,
        recurrence_interval_km: int | str | None = None,
        schedule_status: str = "Pending",
        notes: str | None = None,
    ) -> MaintenanceSchedule:
        """Update a schedule (blocks editing already-completed schedules)."""
        existing = self.schedule_repo.get_by_id(schedule_id)
        if existing.schedule_status == "Completed":
            raise ValidationError(
                "Completed maintenance schedules cannot be modified because they are linked "
                "to service history."
            )

        updated_model = MaintenanceSchedule(
            schedule_id=schedule_id,
            vehicle_id=vehicle_id,
            category_id=category_id,
            provider_id=provider_id,
            title=title,
            due_date=due_date,
            due_odometer=due_odometer,  # type: ignore[arg-type]
            recurrence_interval_days=recurrence_interval_days,  # type: ignore[arg-type]
            recurrence_interval_km=recurrence_interval_km,  # type: ignore[arg-type]
            schedule_status=schedule_status,
            notes=notes,
        )
        saved = self.schedule_repo.update(updated_model)
        saved.urgency_status = self.evaluate_urgency(saved)
        return saved

    def cancel_schedule(self, schedule_id: int) -> None:
        """Cancel a Pending schedule without deleting its audit record."""
        existing = self.schedule_repo.get_by_id(schedule_id)
        if existing.schedule_status == "Completed":
            raise ValidationError("Completed schedules cannot be cancelled.")
        self.schedule_repo.update_status(schedule_id, "Cancelled")

    def delete_schedule(self, schedule_id: int) -> None:
        self.schedule_repo.delete(schedule_id)

    def project_recurring_milestones(
        self,
        schedule: MaintenanceSchedule,
        max_occurrences: int = 4,
    ) -> list[tuple[int, str | None, int | None]]:
        """Project upcoming recurring due milestones as a list of (step, due_date, due_km) tuples."""
        if not schedule.recurrence_interval_days and not schedule.recurrence_interval_km:
            return []

        milestones: list[tuple[int, str | None, int | None]] = []
        next_date = schedule.due_date
        next_km = schedule.due_odometer
        step = 1

        while step <= max_occurrences:
            if schedule.recurrence_interval_days and next_date is not None:
                next_date = add_days(next_date, schedule.recurrence_interval_days)
            if schedule.recurrence_interval_km and next_km is not None:
                next_km += schedule.recurrence_interval_km
            milestones.append((step, next_date, next_km))
            step += 1

        return milestones
