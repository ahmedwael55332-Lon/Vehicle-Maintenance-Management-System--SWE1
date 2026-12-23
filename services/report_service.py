"""Business logic for Dashboard statistics, Category Coverage sets, Reports, and File Export."""

from pathlib import Path
from typing import Any

from database.record_repository import MaintenanceRecordRepository
from database.vehicle_repository import VehicleRepository
from services.schedule_service import ScheduleService
from utils.date_helpers import current_timestamp_str
from utils.file_manager import export_rows_to_csv, export_text_report
from utils.string_helpers import format_currency, truncate_preview


class ReportService:
    """Builds dashboard KPIs, expense/maintenance reports, and CSV/TXT exports."""

    def __init__(
        self,
        vehicle_repo: VehicleRepository,
        record_repo: MaintenanceRecordRepository,
        schedule_service: ScheduleService,
    ) -> None:
        self.vehicle_repo = vehicle_repo
        self.record_repo = record_repo
        self.schedule_service = schedule_service

    def get_dashboard_summary(self, settings: dict[str, Any]) -> dict[str, Any]:
        """Compile all KPI cards, prioritized alerts, and recent activity for the dashboard."""
        due_soon_days = int(settings.get("due_soon_days", 14))
        due_soon_km = int(settings.get("due_soon_km", 500))

        vehicle_counts = self.vehicle_repo.count_by_status()
        expense_summary = self.record_repo.get_expense_summary()
        pending_schedules = self.schedule_service.list_schedules(
            schedule_status="Pending",
            due_soon_days=due_soon_days,
            due_soon_km=due_soon_km,
        )

        overdue_items = [s for s in pending_schedules if s.urgency_status == "Overdue"]
        due_soon_items = [s for s in pending_schedules if s.urgency_status == "Due Soon"]
        recent_records = self.record_repo.get_all(limit=5)

        return {
            "total_vehicles": vehicle_counts["Total"],
            "active_vehicles": vehicle_counts["Active"],
            "total_services": expense_summary["service_count"],
            "total_expenses": expense_summary["total_cost"],
            "overdue_count": len(overdue_items),
            "due_soon_count": len(due_soon_items),
            "alerts": overdue_items + due_soon_items,
            "recent_records": recent_records,
        }

    def get_category_coverage(self, vehicle_id: int) -> dict[str, set[str]]:
        """Compare scheduled vs. completed service categories for a vehicle using sets."""
        schedules = self.schedule_service.list_schedules(vehicle_id=vehicle_id)
        records = self.record_repo.get_vehicle_history(vehicle_id)

        scheduled_categories = {s.category_name for s in schedules if s.category_name}
        completed_categories = {r.category_name for r in records if r.category_name}

        return {
            "scheduled": scheduled_categories,
            "completed": completed_categories,
            "scheduled_not_yet_completed": scheduled_categories - completed_categories,
            "both_scheduled_and_completed": scheduled_categories & completed_categories,
        }

    def generate_maintenance_report(
        self,
        vehicle_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate a structured maintenance summary report dictionary."""
        cfg = settings or {}
        records = self.record_repo.filter_records(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
            newest_first=True,
        )
        schedules = self.schedule_service.list_schedules(
            vehicle_id=vehicle_id,
            schedule_status="Pending",
            due_soon_days=int(cfg.get("due_soon_days", 14)),
            due_soon_km=int(cfg.get("due_soon_km", 500)),
        )

        counts_by_category: dict[str, int] = {}
        for record in records:
            cat = record.category_name or "Uncategorized"
            counts_by_category[cat] = counts_by_category.get(cat, 0) + 1

        scope_label = "All Vehicles"
        if vehicle_id is not None:
            scope_label = self.vehicle_repo.get_by_id(vehicle_id).display_name

        return {
            "report_type": "Maintenance Summary Report",
            "generated_at": current_timestamp_str(),
            "scope": scope_label,
            "start_date": start_date,
            "end_date": end_date,
            "total_completed": len(records),
            "pending_schedules_count": len(schedules),
            "overdue_count": sum(1 for s in schedules if s.urgency_status == "Overdue"),
            "due_soon_count": sum(1 for s in schedules if s.urgency_status == "Due Soon"),
            "counts_by_category": counts_by_category,
            "pending_schedules": schedules,
            "records": records,
        }

    def generate_expense_report(
        self,
        vehicle_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        """Generate a structured maintenance expense report dictionary."""
        summary = self.record_repo.get_expense_summary(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
        )
        by_category = self.record_repo.get_expenses_by_category(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
        )
        by_month = self.record_repo.get_expenses_by_month(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
        )
        by_vehicle = (
            self.record_repo.get_expenses_by_vehicle(start_date=start_date, end_date=end_date)
            if vehicle_id is None
            else []
        )
        records = self.record_repo.filter_records(
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
            newest_first=True,
        )
        top_expenses = sorted(records, key=lambda r: r.cost, reverse=True)[:5]

        scope_label = "All Vehicles"
        if vehicle_id is not None:
            scope_label = self.vehicle_repo.get_by_id(vehicle_id).display_name

        return {
            "report_type": "Expense Summary Report",
            "generated_at": current_timestamp_str(),
            "scope": scope_label,
            "start_date": start_date,
            "end_date": end_date,
            "summary": summary,
            "by_category": by_category,
            "by_month": by_month,
            "by_vehicle": by_vehicle,
            "top_expenses": top_expenses,
            "records": records,
        }

    def get_expense_overview(
        self,
        vehicle_id: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        """Return live expense KPIs and breakdowns for the Expenses view."""
        summary = self.record_repo.get_expense_summary(vehicle_id, start_date, end_date)
        by_category = self.record_repo.get_expenses_by_category(vehicle_id, start_date, end_date)
        by_vehicle = self.record_repo.get_expenses_by_vehicle(start_date, end_date)
        if vehicle_id is not None:
            by_vehicle = [item for item in by_vehicle if item["vehicle_id"] == vehicle_id]
        by_month = self.record_repo.get_expenses_by_month(vehicle_id, start_date, end_date)

        return {
            "summary": summary,
            "by_category": by_category,
            "by_vehicle": by_vehicle,
            "by_month": by_month,
        }

    def format_report_as_text(self, report: dict[str, Any], settings: dict[str, Any]) -> str:
        """Render either a maintenance or expense report as readable formatted text."""
        currency = str(settings.get("currency_symbol", "$"))
        unit = str(settings.get("distance_unit", "km"))
        lines: list[str] = [
            "=" * 64,
            report["report_type"].upper(),
            "=" * 64,
            f"Generated At: {report['generated_at']}",
            f"Scope:        {report['scope']}",
            f"Date Range:   {report['start_date'] or 'Any'} to {report['end_date'] or 'Any'}",
            "-" * 64,
        ]

        if report["report_type"] == "Maintenance Summary Report":
            lines.extend(
                [
                    f"Completed Services: {report['total_completed']}",
                    f"Pending Schedules:  {report['pending_schedules_count']}",
                    f"Overdue / Due Soon: {report['overdue_count']} / {report['due_soon_count']}",
                    "",
                    "Services by Category:",
                ]
            )
            if report["counts_by_category"]:
                for cat_name, count in report["counts_by_category"].items():
                    lines.append(f"  - {cat_name}: {count}")
            else:
                lines.append("  (No completed services match the selected filters.)")
        else:
            summary = report["summary"]
            lines.extend(
                [
                    f"Total Services: {summary['service_count']}",
                    f"Total Cost:     {format_currency(summary['total_cost'], currency)}",
                    f"Average Cost:   {format_currency(summary['average_cost'], currency)}",
                    f"Min / Max Cost: {format_currency(summary['min_cost'], currency)} / "
                    f"{format_currency(summary['max_cost'], currency)}",
                    "",
                    "Spending by Category:",
                ]
            )
            if report["by_category"]:
                for cat_name, total in report["by_category"].items():
                    lines.append(f"  - {cat_name}: {format_currency(total, currency)}")
            else:
                lines.append("  (No expenses match the selected filters.)")

            if report["by_month"]:
                lines.append("")
                lines.append("Spending by Month (YYYY-MM):")
                for period, total in report["by_month"].items():
                    lines.append(f"  - {period}: {format_currency(total, currency)}")

        if report["records"]:
            lines.extend(["", "Detailed Service Records:", "-" * 64])
            for record in report["records"]:
                preview = truncate_preview(record.description, max_length=38)
                lines.append(
                    f"{record.service_date} | {record.plate_number} | {record.category_name} | "
                    f"{record.odometer_at_service:,} {unit} | "
                    f"{format_currency(record.cost, currency)} | {preview}"
                )

        lines.append("=" * 64)
        return "\n".join(lines) + "\n"

    def export_report_to_csv(
        self,
        report: dict[str, Any],
        file_path: Path | str,
        overwrite: bool = True,
    ) -> Path:
        """Export the report's detailed maintenance records to CSV."""
        headers = (
            "Record ID",
            "Service Date",
            "Plate Number",
            "Vehicle",
            "Category",
            "Provider",
            "Odometer",
            "Cost",
            "Invoice Ref",
            "Description",
            "Notes",
        )
        rows = [
            (
                r.record_id,
                r.service_date,
                r.plate_number or "",
                r.vehicle_label or "",
                r.category_name or "",
                r.provider_name or "DIY / Unspecified",
                r.odometer_at_service,
                f"{r.cost:.2f}",
                r.invoice_ref or "",
                r.description,
                r.notes or "",
            )
            for r in report["records"]
        ]
        return export_rows_to_csv(file_path, headers, rows, overwrite=overwrite)

    def export_report_to_txt(
        self,
        report: dict[str, Any],
        file_path: Path | str,
        settings: dict[str, Any],
        overwrite: bool = True,
    ) -> Path:
        """Export a formatted readable text report to disk."""
        content = self.format_report_as_text(report, settings)
        return export_text_report(file_path, content, overwrite=overwrite)
