# Where program starts
import click
<<<<<<< HEAD
<<<<<<< HEAD
from pathlib import Path
from ..static.analyzer import Analyzer
from ..models.findings import Report
=======
from ..dynamic.docker_engine import start_engine
>>>>>>> ed5c1e4 (VERY BUGGY version of instancer software up, need to test if its actually airgapped)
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
<<<<<<< HEAD
def main(target):
    print(f"Testing with target: {target}")

=======
=======
>>>>>>> ed5c1e4 (VERY BUGGY version of instancer software up, need to test if its actually airgapped)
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
    target_path = Path(target).resolve()


    # Run flow, return all potential sinks
    analyzer = Analyzer()
    report = analyzer.analyze(target_path)
    print(report)

    # Sanity check if dynamic testing is possible


    # Run dynamic testing
    if dynamic_engine_path:
        click.echo(f"Starting dynamic engine with: {dynamic_engine_path}")
        start_engine(dynamic_engine_path)


    # Return results