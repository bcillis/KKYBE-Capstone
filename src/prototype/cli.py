"""CLI for the Bench / Harness controller."""

import argparse
import logging
import sys
from pathlib import Path

import coloredlogs

from prototype.controller import HarnessController
from prototype.models.experiment_spec import ExperimentSpec


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    coloredlogs.install(
        level=level,
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level_styles={
            "debug": {"color": "blue"},
            "info": {"color": "green"},
            "warning": {"color": "yellow"},
            "error": {"color": "red"},
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bench / Harness - Kafka experiment controller",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--experiment",
        "-e",
        required=True,
        help="Path to experiment spec (YAML or JSON)",
    )
    parser.add_argument(
        "--compose",
        "-c",
        help="Path to docker-compose directory (enables lifecycle management)",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="harness_results",
        help="Output directory for run records",
    )
    parser.add_argument(
        "--no-cold-read",
        action="store_true",
        help="Skip cold-read phase",
    )
    parser.add_argument(
        "--recovery",
        action="store_true",
        help="Enable recovery phase (requires --compose)",
    )
    parser.add_argument(
        "--no-lifecycle",
        action="store_true",
        help="Do not manage cluster (assume Kafka already running)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Verbose logging",
    )
    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    try:
        path = Path(args.experiment)
        if not path.exists():
            logger.error("Experiment spec not found: %s", path)
            return 1

        if path.suffix.lower() == ".json":
            spec = ExperimentSpec.from_json(str(path))
        else:
            spec = ExperimentSpec.from_yaml(str(path))

        compose_path = None
        if not args.no_lifecycle and args.compose:
            compose_path = str(Path(args.compose).resolve())

        controller = HarnessController(
            spec=spec,
            lifecycle=None,
            compose_path=compose_path,
            output_dir=args.output_dir,
            run_cold_read=not args.no_cold_read,
            run_recovery=args.recovery,
        )

        logger.info("Starting experiment: %s (%d repetitions)", spec.name, spec.repetitions)
        records = controller.run()

        valid = sum(1 for r in records if r.valid)
        logger.info("Completed: %d/%d runs valid", valid, len(records))
        return 0 if valid == len(records) else 1

    except KeyboardInterrupt:
        logger.warning("Interrupted")
        return 130
    except Exception as e:
        logger.exception("Harness failed: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
