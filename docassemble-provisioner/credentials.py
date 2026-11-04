import os
from pathlib import Path
import shlex


path = Path("/configdata/initial_credentials")
values = {}
for name in ("DA_ADMIN_EMAIL", "DA_ADMIN_PASSWORD", "DA_ADMIN_API_KEY"):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is required")
    values[name] = value

if len(values["DA_ADMIN_API_KEY"]) != 32:
    raise RuntimeError("DA_ADMIN_API_KEY must contain exactly 32 characters")

path.parent.mkdir(parents=True, exist_ok=True)
os.umask(0o077)
path.write_text("\n".join(f"export {name}={shlex.quote(value)}" for name, value in values.items()) + "\n", encoding="utf-8")
path.chmod(0o600)
