"""Network diagnostics endpoint (pipeline demonstration).

This router is not registered in app/main.py. The first version of this file
built a shell command from user input, and the pipeline blocked it. This
version starts no process and no shell.
"""

import ipaddress
import socket

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/diagnostics", tags=["diagnostics"])

CHECK_PORT = 443
CHECK_TIMEOUT_SECONDS = 2.0


@router.get("/reachable")
def reachable(host: str) -> dict[str, bool | str]:
    # Accept only a literal IP address. A hostname, an option or shell syntax
    # such as "example.com; cat /etc/passwd" cannot be parsed as one.
    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="host must be an IP address") from exc

    # Refuse private, loopback and link-local ranges, so the endpoint cannot
    # be used to probe the internal network (server-side request forgery).
    if not address.is_global:
        raise HTTPException(status_code=422, detail="host must be a public IP address")

    try:
        with socket.create_connection((str(address), CHECK_PORT), timeout=CHECK_TIMEOUT_SECONDS):
            return {"host": str(address), "reachable": True}
    except OSError:
        return {"host": str(address), "reachable": False}
