"""SQLite repository for Service Providers (workshops/mechanics) CRUD operations."""

import sqlite3

from database.connection import DatabaseManager
from models.provider import ServiceProvider
from utils.date_helpers import current_timestamp_str
from utils.exceptions import (
    DatabaseError,
    DuplicateRecordError,
    NotFoundError,
    ValidationError,
)
from utils.string_helpers import normalize_optional_text
from utils.validators import validate_positive_id, validate_required_text


class ProviderRepository:
    """Handles all parameterized SQLite operations on `service_providers`."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def create(self, provider: ServiceProvider) -> ServiceProvider:
        """Insert a new service provider/workshop."""
        name = validate_required_text(provider.name, "Provider name", 100)
        phone = normalize_optional_text(provider.phone)
        address = normalize_optional_text(provider.address)
        notes = normalize_optional_text(provider.notes)
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO service_providers (name, phone, address, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (name, phone, address, notes, now, now),
                )
                provider_id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            if "unique" in str(exc).lower():
                raise DuplicateRecordError(f"Service provider '{name}' already exists.") from exc
            raise ValidationError(f"Invalid provider data: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to create service provider: {exc}") from exc

        return self.get_by_id(int(provider_id))

    def get_by_id(self, provider_id: int) -> ServiceProvider:
        """Retrieve a service provider by primary key."""
        valid_id = validate_positive_id(provider_id, "Provider ID")
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM service_providers WHERE provider_id = ?",
                (valid_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load service provider: {exc}") from exc
        finally:
            conn.close()

        if row is None:
            raise NotFoundError(f"Service provider with ID {valid_id} was not found.")
        return ServiceProvider.from_row(row)

    def get_by_name(self, name: str) -> ServiceProvider | None:
        """Look up a provider by name (case-insensitive), or None if absent."""
        cleaned = validate_required_text(name, "Provider name", 100)
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM service_providers WHERE name = ? COLLATE NOCASE",
                (cleaned,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to look up service provider: {exc}") from exc
        finally:
            conn.close()

        return ServiceProvider.from_row(row) if row is not None else None

    def get_all(self) -> list[ServiceProvider]:
        """Return all service providers sorted alphabetically."""
        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM service_providers ORDER BY name ASC"
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load service providers: {exc}") from exc
        finally:
            conn.close()

        return [ServiceProvider.from_row(row) for row in rows]

    def search(self, query_text: str) -> list[ServiceProvider]:
        """Case-insensitive search by provider name, phone, or address."""
        cleaned = (query_text or "").strip()
        if not cleaned:
            return self.get_all()

        pattern = f"%{cleaned}%"
        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(
                """
                SELECT * FROM service_providers
                WHERE name LIKE ? COLLATE NOCASE
                   OR COALESCE(phone, '') LIKE ? COLLATE NOCASE
                   OR COALESCE(address, '') LIKE ? COLLATE NOCASE
                ORDER BY name ASC
                """,
                (pattern, pattern, pattern),
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to search service providers: {exc}") from exc
        finally:
            conn.close()

        return [ServiceProvider.from_row(row) for row in rows]

    def update(self, provider: ServiceProvider) -> ServiceProvider:
        """Update an existing service provider."""
        valid_id = validate_positive_id(provider.provider_id, "Provider ID")
        self.get_by_id(valid_id)
        name = validate_required_text(provider.name, "Provider name", 100)
        phone = normalize_optional_text(provider.phone)
        address = normalize_optional_text(provider.address)
        notes = normalize_optional_text(provider.notes)
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE service_providers
                    SET name = ?, phone = ?, address = ?, notes = ?, updated_at = ?
                    WHERE provider_id = ?
                    """,
                    (name, phone, address, notes, now, valid_id),
                )
        except sqlite3.IntegrityError as exc:
            if "unique" in str(exc).lower():
                raise DuplicateRecordError(f"Service provider '{name}' already exists.") from exc
            raise ValidationError(f"Invalid provider update: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update service provider: {exc}") from exc

        return self.get_by_id(valid_id)

    def delete(self, provider_id: int) -> None:
        """Delete a service provider (linked records/schedules retain data with NULL provider_id)."""
        valid_id = validate_positive_id(provider_id, "Provider ID")
        self.get_by_id(valid_id)

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "DELETE FROM service_providers WHERE provider_id = ?",
                    (valid_id,),
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete service provider: {exc}") from exc
