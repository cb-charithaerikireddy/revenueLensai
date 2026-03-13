"""
Check Amazon Bedrock access (credentials, region, list models, optional invoke).
Uses AWS_PROFILE for credentials (default: aws-bedrock).

Usage:
  AWS_PROFILE=aws-bedrock python check_bedrock_access.py
  AWS_PROFILE=aws-bedrock python check_bedrock_access.py --invoke   # also test invoke
  AWS_PROFILE=aws-bedrock AWS_REGION=us-west-2 python check_bedrock_access.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Bedrock access")
    parser.add_argument(
        "--invoke",
        action="store_true",
        help="Also run a minimal invoke (uses a few tokens) to verify runtime access",
    )
    parser.add_argument(
        "--region",
        default=os.environ.get("AWS_REGION", "us-east-1"),
        help="AWS region (default: AWS_REGION or us-east-1)",
    )
    parser.add_argument(
        "--profile",
        default=os.environ.get("AWS_PROFILE", "aws-bedrock"),
        help="AWS profile (default: AWS_PROFILE or aws-bedrock)",
    )
    parser.add_argument(
        "--model",
        default="anthropic.claude-3-5-sonnet-20241022-v2",
        help="Model id or inference profile for --invoke test",
    )
    args = parser.parse_args()

    profile = args.profile
    region = args.region
    print(f"Using AWS_PROFILE={profile}, AWS_REGION={region}\n")

    try:
        session = boto3.Session(profile_name=profile, region_name=region)
    except Exception as e:
        print(f"Failed to create session with profile '{profile}': {e}")
        print("Check that the profile exists in ~/.aws/credentials or env.")
        return 1

    # 1) List foundation models (control plane, no inference cost)
    print("1. Listing foundation models (bedrock:ListFoundationModels)...")
    try:
        bedrock = session.client("bedrock")
        response = bedrock.list_foundation_models(byProvider="Anthropic")
        models = response.get("modelSummaries", [])
        print(f"   OK. Found {len(models)} Anthropic model(s).")
        for m in models[:3]:
            print(f"      - {m.get('modelId', '?')}")
    except Exception as e:
        print(f"   FAILED: {e}")
        return 1

    # 2) Optional: minimal invoke (runtime, uses tokens)
    if args.invoke:
        print(f"\n2. Invoking model {args.model} (bedrock-runtime:InvokeModel)...")
        try:
            runtime = session.client("bedrock-runtime")
            body = json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 64,
                "messages": [{"role": "user", "content": "Reply with one word: OK"}],
            })
            out = runtime.invoke_model(
                modelId=args.model,
                contentType="application/json",
                accept="application/json",
                body=body,
            )
            resp = json.loads(out["body"].read())
            text = ""
            for block in resp.get("content", []):
                if block.get("type") == "text":
                    text += block.get("text", "")
            print(f"   OK. Response: {text.strip() or '(empty)'}")
        except Exception as e:
            print(f"   FAILED: {e}")
            print("   (If using inference profiles, set --model to your profile ID or an on-demand model.)")
            return 1
    else:
        print("\n2. Skipping invoke (use --invoke to test inference).")

    print("\nBedrock access check passed.")
    return 0


if __name__ == "__main__":
    # boto3 is required for this script
    try:
        import boto3
    except ImportError:
        print("boto3 is required. Run: pip install boto3")
        sys.exit(1)
    sys.exit(main())
