# Setup:

Make a new venv: ` python3 -m venv .venv`

Activate venv: `source .venv/bin/activate`

Install packages: `pip install -r requirements.txt`

To install swarmstrike: `pip install -e .` (might need to use after every change to test code)

# Setup update (cryptography):

**Environment:**
- Make a new venv: `python3 -m venv .venv`
- Activate venv: `source .venv/bin/activate`
- Install packages: `pip install -r requirements.txt`

**Build:**
- Generate key pair: `python key_gen.py` (creates `private_key.pem` in your current directory)
- Build the binary: `python build.py -k private_key.pem -c yourCompanyId` (creates a `dist/` folder with the binary)

**Run:**
- Generate manifest: `clear && dist/swarmstrike_yourCompanyId -m path/to/private_key.pem yourCompanyId` (creates `.manifest.json` — move it to your target before the next step)
- Run on target: `clear && dist/swarmstrike_yourCompanyId -t path/to/target`
