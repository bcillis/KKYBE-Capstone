#!/usr/bin/env python3
"""
Run the harness once per plugin type so you can compare metrics across plugins.

Usage:
  PYTHONPATH=src python src/prototype/examples/run_harness_by_plugin.py --spec src/prototype/config/harness_experiment.yaml --plugins local azure s3
  PYTHONPATH=src python src/prototype/examples/run_harness_by_plugin.py -e src/prototype/config/harness_experiment.yaml -p local -c src/prototype/harness/docker -o results/by_plugin
"""

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Tuple

# Add repo `src/` to sys.path when invoked directly.
_src_path = Path(__file__).resolve().parents[3] / "src"
if _src_path.exists():
    sys.path.insert(0, str(_src_path))

from harness.controller import HarnessController
from harness.lifecycle.docker_manager import DockerComposeLifecycle
from harness.metrics.run_record import RunRecord
from harness.models.experiment_spec import ExperimentSpec


DEFAULT_PLUGINS = ["mock", "local"]


def load_spec(path: str) -> ExperimentSpec:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Spec not found: {path}")
    if p.suffix.lower() == ".json":
        return ExperimentSpec.from_json(str(p))
    return ExperimentSpec.from_yaml(str(p))


def run_harness_for_plugin(
    base_spec: ExperimentSpec,
    plugin_type: str,
    output_dir: str,
    compose_path: Optional[str],
    run_cold_read: bool,
    run_recovery: bool,
) -> List[RunRecord]:
    """Override plugin_type (and layout_type/notes) and run the harness once."""
    # Override spec for this plugin (keep rest from base)
    spec_dict = base_spec.to_dict()
    spec_dict["plugin_type"] = plugin_type
    spec_dict["layout_type"] = spec_dict.get("layout_type") or plugin_type
    spec_dict["notes"] = spec_dict.get("notes") or f"Harness run for plugin={plugin_type}"
    spec = ExperimentSpec.from_dict(spec_dict)

    lifecycle = None
    if compose_path:
        lifecycle = DockerComposeLifecycle(compose_path=compose_path)

    controller = HarnessController(
        spec=spec,
        lifecycle=lifecycle,
        output_dir=output_dir,
        run_cold_read=run_cold_read,
        run_recovery=run_recovery,
    )
    return controller.run()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run harness once per plugin type for plugin comparison.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--spec",
        "-e",
        required=True,
        help="Path to base experiment spec (YAML or JSON)",
    )
    parser.add_argument(
        "--plugins",
        "-p",
        nargs="+",
        default=DEFAULT_PLUGINS,
        help=f"Plugin types to run (default: {DEFAULT_PLUGINS})",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="harness_results",
        help="Base output directory; each plugin gets a subdir: <output_dir>/<plugin_type>",
    )
    parser.add_argument(
        "--compose",
        "-c",
        help="Path to docker-compose directory (harness will start/stop cluster per plugin run)",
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
    args = parser.parse_args()

    compose_path = None if args.no_lifecycle else args.compose
    base_spec = load_spec(args.spec)
    run_cold_read = not args.no_cold_read
    run_recovery = args.recovery

    all_records: List[Tuple[str, RunRecord]] = []
    for plugin_type in args.plugins:
        plugin_out = str(Path(args.output_dir) / plugin_type)
        print(f"\n{'='*60}\nRunning harness for plugin_type={plugin_type}\noutput_dir={plugin_out}\n{'='*60}\n")
        try:
            records = run_harness_for_plugin(
                base_spec=base_spec,
                plugin_type=plugin_type,
                output_dir=plugin_out,
                compose_path=compose_path,
                run_cold_read=run_cold_read,
                run_recovery=run_recovery,
            )
            for r in records:
                all_records.append((plugin_type, r))
            valid = sum(1 for r in records if r.valid)
            print(f"  -> {valid}/{len(records)} runs valid for {plugin_type}")
        except Exception as e:
            print(f"  -> FAILED for {plugin_type}: {e}")
            raise

    print("\n" + "="*60)
    print("PLUGIN RUN SUMMARY")
    print("="*60)
    for plugin_type, record in all_records:
        s = record.summary_stats
        p50 = s.get("fetch_latency_p50_ms")
        p99 = s.get("fetch_latency_p99_ms")
        rec = s.get("recovery_latency_ms")
        print(f"  {plugin_type}: valid={record.valid}  fetch_p50_ms={p50}  fetch_p99_ms={p99}  recovery_latency_ms={rec}")
    print(f"\nResults per plugin under: {Path(args.output_dir).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
