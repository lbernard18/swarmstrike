# Where program starts
import click

# The main command
@click.command()
@click.option("-t", "--target", 
    required=False, default="./", 
    help='The target you are running things on (defaults to the current directory)'
)
def main(target):
    print("hello world!", target)
    # Setup/parse command arguments


    # Run flow, return all potential sinks


    # Sanity check if dynamic testing is possible


    # Run dynamic testing


    # Return results