from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from portfolio.reporting import write_portfolio_report


class Command(BaseCommand):
    help = "Generate CSV portfolio and goal summary reports and record the run."

    def add_arguments(self, parser):
        parser.add_argument(
            "--period",
            type=str,
            default=None,
            help="Optional period label (e.g. 2026-12 or 2026-12-14).",
        )
        parser.add_argument(
            "--output-dir",
            type=str,
            default=None,
            help="Optional output folder path.",
        )

    def handle(self, *args, **options):
        default_dir = Path(settings.BASE_DIR) / "reports"
        out_dir = Path(options["output_dir"]) if options["output_dir"] else default_dir
        run = write_portfolio_report(output_dir=out_dir, period_key=options["period"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Generated {run.output_path} ({run.row_count} rows, period={run.period_key})."
            )
        )