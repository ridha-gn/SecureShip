"""Client settings for a payment provider (pipeline demonstration).

The first version of this file hard-coded the API key, and the pipeline
blocked it. The key now comes from the environment, so it is never stored
in Git. In production it would be set as a secret in the hosting platform.
"""

import os

PAYMENT_API_BASE_URL = "https://payments.example.com/v1"


def payment_api_key() -> str:
    key = os.environ.get("PAYMENT_API_KEY")
    if not key:
        raise RuntimeError("PAYMENT_API_KEY is not set")
    return key
