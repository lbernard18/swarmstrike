# Where program starts
import click
from pathlib import Path
from ..static.analyzer import Analyzer
from ..models.findings import Report

# The main command
@click.command()
@click.option("-t", "--target", 
    required=False, default="./", 
    help='The target you are running things on (defaults to the current directory)'
)
def main(target):
    print(f"Testing with target: {target}")

    # Setup/parse command arguments
    target_path = Path(target).resolve()


    # Run flow, return all potential sinks
    analyzer = Analyzer()
    report = analyzer.analyze(target_path)
    print(report)

    # Sanity check if dynamic testing is possible


    # Run dynamic testing


    # Return results