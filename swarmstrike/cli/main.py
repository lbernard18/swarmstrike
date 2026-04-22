# Where program starts
import json
import click
<<<<<<< HEAD
from pathlib import Path
from ..static.analyzer import Analyzer
from ..models.findings import Report
<<<<<<< HEAD
from ..config.loader import build_effective_config, ConfigError
from ..dynamic.docker_engine import *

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
=======
=======
from ..dynamic.docker_engine import start_engine
>>>>>>> ed5c1e4 (VERY BUGGY version of instancer software up, need to test if its actually airgapped)

# The main command
@click.command()
@click.option("-t", "--target", 
    required=False, default="./",
    type=click.Path(exists=True, file_okay=True, dir_okay=True, readable=True),
    help='The target you are running things on (defaults to the current directory)'
)
<<<<<<< HEAD
def main(target):
    print(f"Testing with target: {target}")
>>>>>>> e17d73b (VERY BUGGY version of instancer software up, need to test if its actually airgapped)

=======
@click.option(
    "-d", "--dynamic-engine",
    "dynamic_engine_path",
    required=False,
    type=click.Path(exists=True, dir_okay=True, readable=True),
    help="Path to a file used to start the dynamic Docker engine"
)
def main(target, dynamic_engine_path):
    print("hello world!", target)
>>>>>>> ed5c1e4 (VERY BUGGY version of instancer software up, need to test if its actually airgapped)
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


    # Run dynamic testing
    if dynamic_engine_path:
        click.echo(f"Starting dynamic engine with: {dynamic_engine_path}")
        start_engine(dynamic_engine_path)


    # Return results

if __name__ == "__main__":
    main()