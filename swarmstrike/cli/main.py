# Where program starts
import json
import click
from pathlib import Path

from swarmstrike.static.analyzer import Analyzer
from swarmstrike.config.loader import build_effective_config, ConfigError, load_reports
from swarmstrike.dynamic.docker_engine import start_engine, stop_container
from swarmstrike.frontend.frontend import start_frontend
from swarmstrike.dynamic.dynamic_analyzer_py import PythonDynamicAnalyzer


# # Crypto utils
from ..crypto.manifest_gen import create_manifest
from ..crypto.sig_verif import verify_Signature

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
    "-d",
    "--dynamic",
    required=False,
    is_flag=True,
    help="If we want to run the dynamic testing engine"
)
@click.option(
    "--show-effective-config",
    is_flag=True,
    help="Print the loaded config and exit",
)
# Crypto
@click.option(
    "-m",
    "--manifest",
    "manifest_args",
    nargs=2,
    type=(click.Path(exists=True), str),
    help="Generate a manifest using: -m <key_path> <company_id>",
)

def main(target, config_path, show_effective_config, 
         manifest_args, dynamic,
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


    if show_effective_config:
        print("Printing config below:")
        print(json.dumps(effective_config, indent=2))
        return

    # # TODO: Make this path specified in the config.
    # if not verify_Signature(target_path):
    #     raise click.ClickException("Signature verification failed.")

    print("\n---------- Starting static analysis...  ----------")

    # Run flow, return all potential sinks
    analyzer = Analyzer(effective_config)
    report  = analyzer.analyze(target_path)
    reports = [report.to_dict(target_path)]

    print(f"Static analysis complete. {len(report.findings)} potential flows found.")
    print(report)

    print("\n--- Parameter Configuration ---")
    print("Press Enter to keep the default value '1'")

    default_values = {}

    for endpoint in analyzer.pyctx.endpoint_params:
        if endpoint is None:
            continue

        print(f"\n{endpoint}")
        for val in analyzer.pyctx.endpoint_params[endpoint]:
            user_input = input(f"   Value for '{val}' [default: 1]: ").strip()
            if user_input:
                default_values[val] = user_input
            else:
                default_values[val] = "1"

    # Sanity check if dynamic testing is possible
    if dynamic:
        unique_files = {f.flow.source.file for f in report.findings}

        print("\n----------- Starting dynamic analysis -----------\n")
        for file_path in unique_files:
            try: 
                rel_file_path = file_path.relative_to(target_path.resolve())
                print(f"\n--- Testing File: {file_path.name} ---")
                
                compose_file = effective_config.get("dynamic_testing", {}).get("compose_file")
                port = effective_config.get("dynamic_testing", {}).get("port", 5000)

                container_id = start_engine(
                    filepath=str(target_path), 
                    port=port, 
                    target_file=str(rel_file_path),
                    compose_file=compose_file,
                )

                if not container_id:
                    print("Could not create docker container, trying next file...")
                    continue
                
                relevant_flows = [f.flow for f in report.findings if f.flow.source.file == file_path]
                
                dynamic_analyzer = PythonDynamicAnalyzer(
                    port=port, 
                    ctx=analyzer.pyctx, 
                    default_values=default_values
                )
                dynamic_analyzer.analyze(relevant_flows)
            
            except Exception as e:
                print(f"Error processing {file_path}: {e}")
                container_id = None
            
            finally:
                if container_id:
                    stop_container(container_id)
        
        print("\n----------- Dynamic analysis complete -----------\n")


    # Save and return results
    if load_results:
        reports = load_reports(effective_config["import_results"]) + reports

    if save_results:
        report.save(effective_config["output_dir"], target_path)

    start_frontend(reports, config=effective_config, port = effective_config.get("webapp_port"))
    

if __name__ == "__main__":
    main()