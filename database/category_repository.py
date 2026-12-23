"""SQLite repository for Service Categories lookup CRUD operations."""

import sqlite3

from database.connection import DatabaseManager
from models.category import ServiceCategory
from utils.date_helpers import current_timestamp_str
from utils.exceptions import (
    ConstraintError,
    DatabaseError,
    DuplicateRecordError,
    NotFoundError,
    ValidationError,
)
from utils.string_helpers import normalize_optional_text
from utils.validators import validate_positive_id, validate_required_text


class CategoryRepository:
    """Handles all parameterized SQLite operations on `service_categories`."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def create(self, category: ServiceCategory) -> ServiceCategory:
        """Create a new custom service category."""
        name = validate_required_text(category.name, "Category name", 80)
        description = normalize_optional_text(category.description)
        is_default = 1 if category.is_default else 0
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO service_categories (name, description, is_default, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name, description, is_default, now, now),
                )
                category_id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            if "unique" in str(exc).lower():
                raise DuplicateRecordError(f"Category '{name}' already exists.") from exc
            raise ValidationError(f"Invalid category data: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to create service category: {exc}") from exc

        return self.get_by_id(int(category_id))

    def get_by_id(self, category_id: int) -> ServiceCategory:
        """Retrieve a category by primary key."""
        valid_id = validate_positive_id(category_id, "Category ID")
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM service_categories WHERE category_id = ?",
                (valid_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load category: {exc}") from exc
        finally:
            conn.close()

        if row is None:
            raise NotFoundError(f"Service category with ID {valid_id} was not found.")
        return ServiceCategory.from_row(row)

    def get_by_name(self, name: str) -> ServiceCategory | None:
        """Retrieve a category by name (case-insensitive), or None if absent."""
        cleaned = validate_required_text(name, "Category name", 80)
        conn = self.db_manager.get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM service_categories WHERE name = ? COLLATE NOCASE",
                (cleaned,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to search category: {exc}") from exc
        finally:
            conn.close()

        return ServiceCategory.from_row(row) if row is not None else None

    def get_all(self) -> list[ServiceCategory]:
        """Return all service categories sorted alphabetically."""
        conn = self.db_manager.get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM service_categories ORDER BY name ASC"
            ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load service categories: {exc}") from exc
        finally:
            conn.close()

        return [ServiceCategory.from_row(row) for row in rows]

    def update(self, category: ServiceCategory) -> ServiceCategory:
        """Update an existing service category's name or description."""
        valid_id = validate_positive_id(category.category_id, "Category ID")
        self.get_by_id(valid_id)
        name = validate_required_text(category.name, "Category name", 80)
        description = normalize_optional_text(category.description)
        now = current_timestamp_str()

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE service_categories
                    SET name = ?, description = ?, updated_at = ?
                    WHERE category_id = ?
                    """,
                    (name, description, now, valid_id),
                )
        except sqlite3.IntegrityError as exc:
            if "unique" in str(exc).lower():
                raise DuplicateRecordError(f"Category '{name}' already exists.") from exc
            raise ValidationError(f"Invalid category update: {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update service category: {exc}") from exc

        return self.get_by_id(valid_id)

    def delete(self, category_id: int) -> None:
        """Delete a custom category if it is not referenced by schedules or records."""
        valid_id = validate_positive_id(category_id, "Category ID")
        existing = self.get_by_id(valid_id)
        if existing.is_default:
            raise ConstraintError(
                f"Cannot delete built-in default category '{existing.name}'."
            )

        try:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "DELETE FROM service_categories WHERE category_id = ?",
                    (valid_id,),
                )
        except sqlite3.IntegrityError as exc:
            raise ConstraintError(
                f"Cannot delete category '{existing.name}' because it is currently used "
                "by maintenance schedules or records."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete service category: {exc}") from exc
