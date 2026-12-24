"""Network diagnostics endpoint.

INSECURE ON PURPOSE - pipeline demonstration only.
This router is not registered in app/main.py, so the endpoint is never
reachable. It exists to show Semgrep blocking a command injection.
"""

import subprocess

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/diagnostics", tags=["diagnostics"])


@router.get("/ping")
def ping(host: str) -> dict[str, str]:
    # The caller controls "host", and the string is run by a shell.
    # host = "example.com; cat /etc/passwd" would run a second command.
    result = subprocess.run(f"ping -c 1 {host}", shell=True, capture_output=True, text=True)
    return {"output": result.stdout}
