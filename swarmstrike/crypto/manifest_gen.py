import json
import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from datetime import datetime, timezone, timedelta

def create_manifest(company_id, private_key_path, validity_days=7):
    with open(private_key_path, "rb") as f:
        private_key = serialization.load_pem_private_key(f.read(), password=None)

    now = datetime.now(timezone.utc)
    expires_time = now + timedelta(days=validity_days)


    manifest_data = json.dumps({
        "companyId": company_id,
        "issuedTime": now.isoformat(),
        "expiredTime": expires_time.isoformat(),
        }).encode('utf-8')

    print("Manifest data to be signed:")
    print(manifest_data.decode('utf-8'))

    signature = private_key.sign(
        manifest_data,
        ec.ECDSA(hashes.SHA256())
    )

    manifest = {
        "data": manifest_data.decode('utf-8'),
        "signature": base64.b64encode(signature).decode('utf-8')
    }

    with open(".manifest.json", "w") as f:
        json.dump(manifest, f)

