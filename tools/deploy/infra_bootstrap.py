"""Create the Terraform state bucket (Spec 018 R4, design §4).

Justin runs this. Agents do not call AWS.

    make infra-bootstrap

Creates ``w2a-tfstate-<account-id>`` in ``ap-south-1`` with versioning,
SSE-S3 encryption, public access blocked and a TLS-only bucket policy, then
writes git-ignored ``infra/terraform/backend.hcl``. Exit 0 ok, 2 error.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_PATH = REPO_ROOT / "infra" / "terraform" / "backend.hcl"
REGION = "ap-south-1"
EXIT_OK = 0
EXIT_ERROR = 2


class BootstrapError(Exception):
    """The bootstrap step could not run."""


def _aws(args: list[str], *, input_text: str | None = None) -> str:
    try:
        completed = subprocess.run(
            ["aws", *args],
            check=False,
            capture_output=True,
            text=True,
            input=input_text,
        )
    except FileNotFoundError as exc:
        raise BootstrapError("aws CLI is not installed") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise BootstrapError(f"aws {' '.join(args)} failed: {detail}")
    return completed.stdout


def account_id() -> str:
    raw = _aws(["sts", "get-caller-identity", "--output", "json"])
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BootstrapError("sts get-caller-identity returned invalid JSON") from exc
    value = payload.get("Account")
    if not isinstance(value, str) or not value.isdigit():
        raise BootstrapError("sts get-caller-identity did not return an account id")
    return value


def bucket_name(account: str) -> str:
    return f"w2a-tfstate-{account}"


def tls_only_policy(bucket: str) -> str:
    return json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "DenyInsecureTransport",
                    "Effect": "Deny",
                    "Principal": "*",
                    "Action": "s3:*",
                    "Resource": [
                        f"arn:aws:s3:::{bucket}",
                        f"arn:aws:s3:::{bucket}/*",
                    ],
                    "Condition": {"Bool": {"aws:SecureTransport": "false"}},
                }
            ],
        }
    )


def ensure_bucket(bucket: str) -> None:
    listed = subprocess.run(
        ["aws", "s3api", "head-bucket", "--bucket", bucket],
        check=False,
        capture_output=True,
        text=True,
    )
    if listed.returncode != 0:
        _aws(
            [
                "s3api",
                "create-bucket",
                "--bucket",
                bucket,
                "--region",
                REGION,
                "--create-bucket-configuration",
                f"LocationConstraint={REGION}",
            ]
        )
    _aws(
        [
            "s3api",
            "put-bucket-versioning",
            "--bucket",
            bucket,
            "--versioning-configuration",
            "Status=Enabled",
        ]
    )
    _aws(
        [
            "s3api",
            "put-bucket-encryption",
            "--bucket",
            bucket,
            "--server-side-encryption-configuration",
            json.dumps(
                {
                    "Rules": [
                        {
                            "ApplyServerSideEncryptionByDefault": {
                                "SSEAlgorithm": "AES256"
                            }
                        }
                    ]
                }
            ),
        ]
    )
    _aws(
        [
            "s3api",
            "put-public-access-block",
            "--bucket",
            bucket,
            "--public-access-block-configuration",
            "BlockPublicAcls=true,IgnorePublicAcls=true,"
            "BlockPublicPolicy=true,RestrictPublicBuckets=true",
        ]
    )
    _aws(
        [
            "s3api",
            "put-bucket-policy",
            "--bucket",
            bucket,
            "--policy",
            tls_only_policy(bucket),
        ]
    )


def write_backend(bucket: str) -> None:
    BACKEND_PATH.write_text(
        "\n".join(
            [
                f'bucket       = "{bucket}"',
                'key          = "prod/terraform.tfstate"',
                f'region       = "{REGION}"',
                "encrypt      = true",
                "use_lockfile = true",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    try:
        account = account_id()
        bucket = bucket_name(account)
        ensure_bucket(bucket)
        write_backend(bucket)
    except BootstrapError as exc:
        print(f"infra-bootstrap: {exc}", file=sys.stderr)
        return EXIT_ERROR
    print(f"infra-bootstrap: bucket {bucket} ready; wrote {BACKEND_PATH}")
    print("Copy infra/terraform/terraform.tfvars.example to terraform.tfvars")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
