import json
import base64
import sys
from pathlib import Path
from datetime import datetime, timezone
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from .config import PUBLIC_KEY, COMPANY_ID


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

        expired_datetime = content.get("expiredTime")
        if not expired_datetime:
            raise ValueError("Missing Expiration Time")

        expired_time = datetime.fromisoformat(expired_datetime.replace('Z', '+00:00'))
        if datetime.now(timezone.utc) > expired_time:
            raise ValueError("Manifest has expired on " + expired_time.isoformat())

        print("Verification Successful. Swarmstrike is now running, be ready !!!")
        return True

    except Exception as error:
        print(f"Security Verification Failed: {error}")
        sys.exit(1)

if __name__ == "__main__":
    verify_Signature()