# Where program starts
import click

@click.command()
@click.argument("target", required=False)
def main(target):
    print("hello world!")