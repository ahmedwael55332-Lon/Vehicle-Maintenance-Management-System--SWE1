"""Business logic for Vehicle Management."""

from database.vehicle_repository import VehicleRepository
from models.vehicle import Vehicle
from utils.exceptions import ValidationError
from utils.validators import VEHICLE_STATUS_SET, validate_choice, validate_non_negative_int


class VehicleService:
    """Coordinates vehicle workflows, normalization, odometer guards, and grouping."""

    def __init__(self, vehicle_repo: VehicleRepository) -> None:
        self.vehicle_repo = vehicle_repo

    def add_vehicle(
        self,
        plate_number: str,
        make: str,
        model: str,
        year: int | str,
        fuel_type: str,
        current_odometer: int | str = 0,
        status: str = "Active",
        vin: str | None = None,
        notes: str | None = None,
    ) -> Vehicle:
        """Create and persist a new vehicle profile."""
        vehicle = Vehicle(
            plate_number=plate_number,
            make=make,
            model=model,
            year=year,  # type: ignore[arg-type]
            fuel_type=fuel_type,
            current_odometer=current_odometer,  # type: ignore[arg-type]
            status=status,
            vin=vin,
            notes=notes,
        )
        return self.vehicle_repo.create(vehicle)

    def get_vehicle(self, vehicle_id: int) -> Vehicle:
        return self.vehicle_repo.get_by_id(vehicle_id)

    def list_vehicles(self, status: str | None = None) -> list[Vehicle]:
        return self.vehicle_repo.get_all(status=status)

    def search_vehicles(self, query_text: str = "", status: str | None = None) -> list[Vehicle]:
        return self.vehicle_repo.search(query_text=query_text, status=status)

    def update_vehicle(
        self,
        vehicle_id: int,
        plate_number: str,
        make: str,
        model: str,
        year: int | str,
        fuel_type: str,
        current_odometer: int | str,
        status: str,
        vin: str | None = None,
        notes: str | None = None,
        allow_odometer_decrease: bool = False,
    ) -> Vehicle:
        """Update an existing vehicle while protecting against accidental odometer rollback."""
        vehicle = Vehicle(
            vehicle_id=vehicle_id,
            plate_number=plate_number,
            make=make,
            model=model,
            year=year,  # type: ignore[arg-type]
            fuel_type=fuel_type,
            current_odometer=current_odometer,  # type: ignore[arg-type]
            status=status,
            vin=vin,
            notes=notes,
        )
        return self.vehicle_repo.update(vehicle, allow_odometer_decrease=allow_odometer_decrease)

    def quick_update_odometer(
        self,
        vehicle_id: int,
        new_odometer: int | str,
        allow_decrease: bool = False,
    ) -> Vehicle:
        """Update only a vehicle's odometer reading."""
        existing = self.vehicle_repo.get_by_id(vehicle_id)
        parsed = validate_non_negative_int(new_odometer, "Current odometer")
        if parsed < existing.current_odometer and not allow_decrease:
            raise ValidationError(
                f"New odometer reading ({parsed:,}) cannot be lower than the current reading "
                f"({existing.current_odometer:,})."
            )
        self.vehicle_repo.update_odometer(vehicle_id, parsed)
        return self.vehicle_repo.get_by_id(vehicle_id)

    def set_vehicle_status(self, vehicle_id: int, new_status: str) -> Vehicle:
        """Transition a vehicle's lifecycle status (Active, Inactive, or Sold)."""
        valid_status = validate_choice(new_status, VEHICLE_STATUS_SET, "Vehicle status")
        existing = self.vehicle_repo.get_by_id(vehicle_id)
        existing.status = valid_status
        return self.vehicle_repo.update(existing, allow_odometer_decrease=True)

    def delete_vehicle(self, vehicle_id: int) -> None:
        """Delete a vehicle without service history (FK RESTRICT blocks vehicles with history)."""
        self.vehicle_repo.delete(vehicle_id)

    def count_by_status(self) -> dict[str, int]:
        return self.vehicle_repo.count_by_status()

    def group_vehicles_by_prefix(self) -> dict[str, list[Vehicle]]:
        """Group vehicles in a dictionary using the sliced prefix of their license plates."""
        grouped: dict[str, list[Vehicle]] = {}
        for vehicle in self.vehicle_repo.get_all():
            prefix = vehicle.plate_prefix or "OTHER"
            grouped.setdefault(prefix, []).append(vehicle)
        return grouped
