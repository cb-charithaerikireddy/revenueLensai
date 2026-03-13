"""
Load AWS credentials from .env.bedrock file or environment.
"""
from __future__ import annotations

import os
from pathlib import Path


def load_credentials(env_file: str | Path | None = None) -> dict[str, str]:
    """
    Load AWS credentials from .env.bedrock file (if exists) or environment.
    Returns dict with AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN, AWS_REGION.
    """
    env_file = env_file or Path(__file__).resolve().parent / ".env.bedrock"
    env_file = Path(env_file)

    if env_file.exists():
        with open(env_file, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip()
                    if key and value:
                        os.environ[key] = value

    return {
        "AWS_ACCESS_KEY_ID": os.environ.get("AWS_ACCESS_KEY_ID", ""),
        "AWS_SECRET_ACCESS_KEY": os.environ.get("AWS_SECRET_ACCESS_KEY", ""),
        "AWS_SESSION_TOKEN": os.environ.get("AWS_SESSION_TOKEN", ""),
        "AWS_REGION": os.environ.get("AWS_REGION", "us-east-1"),
    }


def get_bedrock_client(region_name: str | None = None):
    """Get a boto3 bedrock-runtime client with loaded credentials."""
    import boto3

    creds = load_credentials()
    region = region_name or creds.get("AWS_REGION", "us-east-1")

    return boto3.client(
        "bedrock-runtime",
        region_name=region,
        aws_access_key_id=creds.get("AWS_ACCESS_KEY_ID") or None,
        aws_secret_access_key=creds.get("AWS_SECRET_ACCESS_KEY") or None,
        aws_session_token=creds.get("AWS_SESSION_TOKEN") or None,
    )
