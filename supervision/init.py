"""Generate credentials once, locally, for Docker Compose."""
from pathlib import Path
import secrets

path = Path(__file__).with_name(".env")
if not path.exists():
    with path.open("x") as env:
        for name in ("DB_PASSWORD", "GF_PASSWORD", "INFLUX_TOKEN"):
            print(name + "=" + secrets.token_hex(32), file=env)
print("Local .env ready. Keep this file private.")
