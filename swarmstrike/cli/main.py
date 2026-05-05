# Where program starts
import json
import click
from pathlib import Path
from ..static.analyzer import Analyzer
from ..config.loader import build_effective_config, ConfigError, load_reports
from ..frontend.frontend import start_frontend

# The main command
@click.command()
@click.option(
    "-t", "--target", 
    required=False, default="./", 
    help='The target you are running things on (defaults to the current directory)'
)
@click.option(
    "-l", "--load-previous", "load_results",
    required=False, is_flag=True, 
    help="If we want to load results from previous runs"
)
@click.option(
    "-s", "--save-results", "save_results",
    required=False, is_flag=True, 
    help="If we want to load results from previous runs"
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
    "--show-effective-config",
    is_flag=True,
    help="Print the loaded config and exit",
)

def main(target, config_path, show_effective_config,
         load_results, save_results, ):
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
    analyzer = Analyzer(effective_config)
    report  = analyzer.analyze(target_path)
    reports = [report.to_dict(target_path)]

    # Sanity check if dynamic testing is possible


    # Run dynamic testing


    # Save and return results
    if load_results:
        reports = load_reports(effective_config["import_results"]) + reports

    if save_results:
        report.save(effective_config["output_dir"], target_path)

    start_frontend(reports)
    

if __name__ == "__main__":
    main()