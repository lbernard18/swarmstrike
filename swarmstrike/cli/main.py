# Where program starts
import json
import click
from pathlib import Path
from ..static.analyzer import Analyzer
from ..models.findings import Report
from ..config.loader import build_effective_config, ConfigError
from ..dynamic.docker_engine import *
from ..dynamic.dynamic_analyzer_py import PythonDynamicAnalyzer

# The main command
@click.command()
@click.option(
    "-t", "--target", 
    required=False, default="./", 
    help='The target you are running things on (defaults to the current directory)'
)

@click.option(
    "-c",
    "--config",
    "config_path",
    required=False,
    default=None,
    help="Optional local YAML config file",
)
@click.option(
    "-d",
    "--dynamic",
    required=False,
    default=False,
    help="If we want to run the dynamic testing engine"
)
@click.option(
    "--show-effective-config",
    is_flag=True,
    help="Print the loaded config and exit",
)

def main(target, config_path, dynamic, show_effective_config):
    # print(f"Testing with target: {target}")

    # Setup/parse command arguments
    try:
        effective_config = build_effective_config(
            target_path=target,
            config_path=config_path,
        )
    except ConfigError as e:
        raise click.ClickException(str(e))

    target_path = Path(effective_config["target_path"])

    print("Input validated. Config is ready for static analysis.")

    # Temp for now
    if dynamic:
        # TODO: compose file config, port config.
        start_engine(target_path)
        return

    if show_effective_config:
        print("Printing config below:")
        print(json.dumps(effective_config, indent=2))
        return

    # Run flow, return all potential sinks
    analyzer = Analyzer(effective_config)
    report = analyzer.analyze(target_path)
    print(report)

    # Sanity check if dynamic testing is possible
    if dynamic:
        dynamic_analyzer = PythonDynamicAnalyzer(port=5000)
        dynamic_analyzer.analyze(5000, report.findings.map(lambda f: f.flow))

        


    # Run dynamic testing


    # Return results

if __name__ == "__main__":
    main()