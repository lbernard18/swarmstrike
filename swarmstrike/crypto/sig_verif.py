import json
import base64
import sys
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

PUBLIC_KEY = "3059301306072a8648ce3d020106082a8648ce3d0301070342000488ef68a13bac6432705516c7c4bfc04a003766cb3ddb2a5ba81b3c2e5b1c1423d834d69651054b5279a5302521d00008d467da6e3806bdb2eca9d792074abed8"
COMPANY_ID = "Company_A"

def verify_Signature(path: Path):
    try:
        public_key = serialization.load_der_public_key(
            bytes.fromhex(PUBLIC_KEY)
        )

        with open(path / ".manifest.json", "r") as f:
            manifest = json.load(f)

        data = manifest['data'].encode('utf-8')
        signature = base64.b64decode(manifest['signature'])

        public_key.verify(signature, data, ec.ECDSA(hashes.SHA256()))

        content = json.loads(data)
        if content.get("companyId") != COMPANY_ID:
            raise ValueError("Company ID Mismatch")

        print("Verification Successful. Swarmstrike is now running, be ready !!!")
        return True

    except Exception as error:
        print(f"Security Verification Failed: {error}")
        sys.exit(1)

if __name__ == "__main__":
    verify_Signature()