"""Unit tests for validators, string processing helpers, and date helpers."""

import unittest

from utils.date_helpers import add_days, extract_year_month, parse_iso_date
from utils.exceptions import ValidationError
from utils.string_helpers import (
    extract_plate_prefix,
    format_currency,
    normalize_optional_text,
    normalize_plate,
    normalize_vin,
    truncate_preview,
)
from utils.validators import (
    validate_cost,
    validate_date_range,
    validate_iso_date,
    validate_non_negative_int,
    validate_plate_number,
    validate_vin,
    validate_year,
)


class TestStringAndDateHelpers(unittest.TestCase):
    def test_plate_normalization_and_prefix_slicing(self) -> None:
        self.assertEqual(normalize_plate("  abc - 123  "), "ABC-123")
        self.assertEqual(extract_plate_prefix("abc - 123"), "ABC")
        self.assertEqual(extract_plate_prefix("fleet01"), "FLE")

    def test_optional_text_and_vin(self) -> None:
        self.assertIsNone(normalize_optional_text("   "))
        self.assertEqual(normalize_vin(" 1hg cm8 263 "), "1HGCM8263")
        self.assertIsNone(normalize_vin("  "))

    def test_preview_truncation_and_currency(self) -> None:
        long_text = "Replaced front ceramic brake pads and resurfaced both rotors"
        preview = truncate_preview(long_text, max_length=25)
        self.assertTrue(preview.endswith("..."))
        self.assertLessEqual(len(preview), 25)
        self.assertEqual(format_currency(1234.5, "$"), "$1,234.50")

    def test_date_helpers(self) -> None:
        self.assertEqual(parse_iso_date("2026-12-23").year, 2026)
        self.assertEqual(extract_year_month("2026-12-23"), "2026-12")
        self.assertEqual(add_days("2026-12-25", 10), "2027-01-04")


class TestValidators(unittest.TestCase):
    def test_invalid_inputs_raise_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            validate_plate_number(" ")
        with self.assertRaises(ValidationError):
            validate_vin("bad-vin!")
        with self.assertRaises(ValidationError):
            validate_year(1850)
        with self.assertRaises(ValidationError):
            validate_non_negative_int(-10, "Odometer")
        with self.assertRaises(ValidationError):
            validate_cost("-5.25")
        with self.assertRaises(ValidationError):
            validate_cost("abc")
        with self.assertRaises(ValidationError):
            validate_iso_date("2026-02-30", "Service date")
        with self.assertRaises(ValidationError):
            validate_date_range("2026-12-10", "2026-12-01")

    def test_future_service_date_blocked(self) -> None:
        with self.assertRaises(ValidationError):
            validate_iso_date("2099-01-01", "Service date", allow_future=False)

    def test_valid_cost_rounding(self) -> None:
        self.assertEqual(validate_cost("125.678"), 125.68)
        self.assertEqual(validate_cost(0), 0.0)


if __name__ == "__main__":
    unittest.main()
