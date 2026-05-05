# Where program starts
import json
import click
from pathlib import Path

from swarmstrike.static.analyzer import Analyzer
from swarmstrike.models.findings import Report
from swarmstrike.config.loader import build_effective_config, ConfigError

# # Crypto utils
from swarmstrike.crypto.manifest_gen import create_manifest
from swarmstrike.crypto.sig_verif import verify_Signature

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
@click.option(
    "-d",
    "--dynamic",
    "dynamic",
    is_flag=True,
    help="Dynamic analysis engine",
)

<<<<<<< HEAD
# Crypto
@click.option(
    "-m",
    "--manifest",
    "manifest_args",
    nargs=2,
    type=(click.Path(exists=True), str),
    help="Generate a manifest using: -m <key_path> <company_id>",
)

def main(target, config_path, show_effective_config, manifest_args, dynamic):
=======
def main(target, config_path, dynamic, show_effective_config):
>>>>>>> 2e5e459d59e27af19488254fccd318929327aeed
    # print(f"Testing with target: {target}")

    # Setup/parse command arguments
    try:
        effective_config = build_effective_config(
            target_path=target,
            config_path=config_path,
        )
    except ConfigError as e:
        raise click.ClickException(str(e))

    # Crypto manifest generation
    if manifest_args:
        (private_key_path, company_id) = manifest_args
        try:
            create_manifest(company_id, private_key_path)
            click.echo(f"Success: Manifest generated using {private_key_path}, see .manifest.json in your current directory (ls -la).")
            return
        except Exception as e:
            raise click.ClickException(f"Manifest generation failed: {e}")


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

    if not verify_Signature(target_path):
        raise click.ClickException("Signature verification failed.")


    # Run flow, return all potential sinks
    analyzer = Analyzer(effective_config)
    report = analyzer.analyze(target_path)
    print(report)

    # Sanity check if dynamic testing is possible


    # Run dynamic testing


    # Return results

if __name__ == "__main__":
    main()