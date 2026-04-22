# Where program starts
import click
from ..dynamic.docker_engine import start_engine

# The main command
@click.command()
@click.option("-t", "--target", 
    required=False, default="./",
    type=click.Path(exists=True, file_okay=True, dir_okay=True, readable=True),
    help='The target you are running things on (defaults to the current directory)'
)
@click.option(
    "-d", "--dynamic-engine",
    "dynamic_engine_path",
    required=False,
    type=click.Path(exists=True, dir_okay=True, readable=True),
    help="Path to a file used to start the dynamic Docker engine"
)
def main(target, dynamic_engine_path):
    print("hello world!", target)
    # Setup/parse command arguments


    # Run flow, return all potential sinks


    # Sanity check if dynamic testing is possible


    # Run dynamic testing
    if dynamic_engine_path:
        click.echo(f"Starting dynamic engine with: {dynamic_engine_path}")
        start_engine(dynamic_engine_path)


    # Return results