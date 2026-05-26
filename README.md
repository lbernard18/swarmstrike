# Setup:

**Environment:**
- Make a new venv: `python3 -m venv .venv`
- Activate venv: `source .venv/bin/activate`
- Install packages: `pip install -r requirements.txt`

**Build:**
- Generate key pair: `python key_gen.py` (creates `private_key.pem` in your current directory)
<!-- - Build the binary: `python build.py -k private_key.pem -c yourCompanyId` (creates a `dist/` folder with the binary) -->
- build swarmstrike: `pip install -e .`
- build the binary: `python build.py -k private_key.pem -c yourCompanyId` (creates a `dist/` folder with the binary)


**Run:**
- Generate manifest: `clear && dist/swarmstrike_yourCompanyId -m path/to/private_key.pem yourCompanyId` (creates `.manifest.json`)
- move generated `manifest.json` to your target before the next step
<!-- - Run on target: `clear && dist/swarmstrike_yourCompanyId -t path/to/target` -->
- Run on target: `swarmstrike -t path/to/target`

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
Swarmstrike loads a custom config (set by the `-c [PATH_TO_CONFIG]` setting)

An example config can be found in `template.yaml`.


# Components of Swarmstrike:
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

