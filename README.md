# SwarmStrike

SwarmStrike is a hybrid static and dynamic analysis tool designed to help developers and security teams identify and fix exploitable vulnerabilities in Python web applications. Most static analyzers flag numerous potential issues that may not be exploitable in practice. SwarmStrike combines taint-tracking static analysis with automated payload delivery to produce ranked, actionable vulnerability reports.

## How It Works
1. **Configuration:** Submit a target codebase and an optional YAML config specifying custom sources, sinks, and sanitizers.
2. **Static Analysis:** Parses the Python AST, builds a data-flow graph, and traces tainted data from sources to sinks.
3. **Dynamic Testing:** Spins up the target application inside a localhost-bound Docker container, sends targeted payloads to flagged endpoints, and monitors server responses.
4. **Reporting:** Aggregates findings, ranks them by severity, and serves a local Flask/Jinja2 web report (`127.0.0.1:7777`) with remediation guidance.

## Security Model
Analyzed applications run inside Docker containers bound strictly to `127.0.0.1` to contain the blast radius of untrusted or buggy code. Access and target authorization are enforced via a per-company cryptographic signing system using manifests (`.manifest.json`) and public-key verification.

# Setup (Linux/WSL2):

**Prerequisites:**
- Python 3.11+ with `venv` and `pip`
- Docker daemon running and reachable from Linux (`docker ps` must succeed). On WSL2 with Docker Desktop: enable **Settings -> Resources -> WSL Integration** for your distro.
- Port `5000` (dynamic containers) and `7777` (web UI) free before running.

**Environment:**
- Make a new venv: `python3 -m venv .venv`
- Activate venv: `source .venv/bin/activate`
- Install packages: `pip install -r requirements.txt`

**Build & Crypto:**
- Generate key pair: `python key_gen.py` (creates `private_key.pem` in your current directory)
- Sync the generated public key into `swarmstrike/crypto/config.py`
- Build swarmstrike: `pip install -e .`

**Run:**
- Generate manifest: `swarmstrike -m path/to/private_key.pem <company_id>`
- Move the generated .manifest.json into the target directory before running analysis.
- Static analysis + UI: `swarmstrike -t path/to/target`
- Static + dynamic analysis (Docker): `swarmstrike -t path/to/target -d`

# Command line arguments
| Argument                             | Shorthand | Description                                            | Default |
| ------------------------------------ | ----- | ------------------------------------------------------ | ------- |
| `--target`                           | `-t`  | The target you are running things on                   | `./`    |
| `--load-previous`                    | `-l`  | Load results from previous runs                        | `False` |
| `--save-results`                     | `-s`  | Save results from the current run                      | `False` |
| `--config`                           | `-c`  | Optional local YAML config file                        | `None`  |
| `--dynamic`                          | `-d`  | Run the dynamic testing engine                         | `False` |
| `--show-effective-config`            | n/a     | Print the loaded config and exit                       | `False` |
| `--manifest <key_path> <company_id>` | `-m`  | Generate a manifest using a private key and company ID | `None`  |



# Custom Configs:
SwarmStrike loads a custom config (set by the `-c [PATH_TO_CONFIG]` setting)

An example config can be found in `template.yaml`.


# Components of SwarmStrike:
| Directory   | Description                |
| ----------- | -------------------------- |
| `cli/`      | The main CLI               |
| `config/`   | Custom configs and loaders |
| `crypto/`   | Signatures/verification    |
| `dynamic/`  | Dynamic tester             |
| `frontend/` | Frontend code              |
| `models/`   | All AST models/reports     |
| `static/`   | Static analysis            |
| `utils/`    | Utils (currently empty)    |

