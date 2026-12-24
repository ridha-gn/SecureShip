"""Test cases for the custom Semgrep rules. This file is never executed.

`semgrep test` checks that every line marked "ruleid" is reported and every
line marked "ok" is not. It is excluded from the real scan in .semgrepignore
because it contains insecure code on purpose.
"""

import logging
import secrets

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)


def compare(provided, settings):
    # ruleid: secureship-secret-compared-without-constant-time
    if provided == settings.api_key.get_secret_value():
        return True
    # ruleid: secureship-secret-compared-without-constant-time
    if settings.api_key.get_secret_value() != provided:
        return False
    # ok: secureship-secret-compared-without-constant-time
    return secrets.compare_digest(provided, settings.api_key.get_secret_value())


def log(settings):
    # ruleid: secureship-secret-written-to-log
    print("key is", settings.api_key.get_secret_value())
    # ruleid: secureship-secret-written-to-log
    logger.info("key=%s", settings.api_key.get_secret_value())
    # ruleid: secureship-secret-written-to-log
    logger.warning(f"key={settings.api_key.get_secret_value()}")
    # ok: secureship-secret-written-to-log
    logger.info("API key configured: %s", settings.api_key is not None)


def cors(app):
    # ruleid: secureship-cors-wildcard-origin
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True)
    # ok: secureship-cors-wildcard-origin
    app.add_middleware(CORSMiddleware, allow_origins=["https://example.com"])


def debug():
    # ruleid: secureship-debug-mode-enabled
    app = FastAPI(debug=True)
    # ruleid: secureship-debug-mode-enabled
    uvicorn.run(app, reload=True)
    # ok: secureship-debug-mode-enabled
    return FastAPI(title="SecureShip")
