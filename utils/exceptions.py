"""Custom exception hierarchy for the Vehicle Maintenance Management System.

Using domain-specific exceptions keeps error handling consistent across the
database, business logic, file handling, and (future) GUI layers.
"""


class AppError(Exception):
    """Base class for all application-level errors."""


class ValidationError(AppError):
    """Raised when user input or domain rules fail validation."""


class DuplicateRecordError(AppError):
    """Raised when inserting or updating a record violates a uniqueness rule."""


class ConstraintError(AppError):
    """Raised when an operation violates relational integrity (e.g., FK restrict)."""


class NotFoundError(AppError):
    """Raised when a requested record cannot be found in the database."""


class DatabaseError(AppError):
    """Raised when an unexpected SQLite database error occurs."""


class FileOperationError(AppError):
    """Raised when reading from or writing to an external file fails."""
