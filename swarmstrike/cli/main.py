# Where program starts
import json
import click
from pathlib import Path
from ..static.analyzer import Analyzer
from ..models.findings import Report
<<<<<<< HEAD
from ..config.loader import build_effective_config, ConfigError
=======
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)

# The main command
@click.command()
@click.option(
    "-t", "--target", 
    required=False, default="./", 
    help='The target you are running things on (defaults to the current directory)'
)
<<<<<<< HEAD
=======
def main(target):
    print(f"Testing with target: {target}")

    # Setup/parse command arguments
    target_path = Path(target).resolve()
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)

@click.option(
    "-c",
    "--config",
    "config_path",
    required=False,
    default=None,
    help="Optional local YAML config file",
)
@click.option(
    "--show-effective-config",
    is_flag=True,
    help="Print the loaded config and exit",
)

def main(target, config_path, show_effective_config):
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

    if show_effective_config:
        print("Printing config below:")
        print(json.dumps(effective_config, indent=2))
        return

    # Run flow, return all potential sinks
<<<<<<< HEAD
    analyzer = Analyzer(effective_config)
=======
    analyzer = Analyzer()
>>>>>>> 0684aa8 (lock in and finish up visitor code for python)
    report = analyzer.analyze(target_path)
    print(report)

    # Sanity check if dynamic testing is possible


    # Run dynamic testing


    # Return results

if __name__ == "__main__":
    main()