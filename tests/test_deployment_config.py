"""Generated deployment configuration preserves values and private file modes."""

import json
import os
from pathlib import Path
import subprocess

import pytest
from dotenv import dotenv_values

from scripts.deployment_values import inventory, variables, write_json
from scripts.setup import (
    config_number,
    config_scalar,
    hcl_scalar,
    parse_args,
    write_env,
    write_tfvars,
)


def test_generated_config_quotes_values_and_restricts_permissions(
    tmp_path, monkeypatch
):
    monkeypatch.setattr("sys.argv", ["setup.py"])
    args = parse_args()
    args.config_file = '/tmp/operator config #1/"profile"'
    args.app_title = 'Review "London" # team'
    args.compartment_id = "ocid1.compartment.oc1..exampleproject"
    args.parent_compartment_id = "ocid1.compartment.oc1..exampleparent"
    args.tenancy_id = "ocid1.tenancy.oc1..exampletenancy"
    args.home_region = "example-region"
    args.allowed_ingress_cidr = "203.0.113.10/32"
    args.ssh_public_key_path = '/tmp/operator folder/${literal}/"key".pub'
    (tmp_path / "terraform").mkdir()
    monkeypatch.setattr("scripts.setup.PROJECT_ROOT", tmp_path)
    write_env(args, "example-region", "example-region", "cohere.example", "example")
    write_tfvars(args, "example-region", "example-region", "example")
    parsed = dotenv_values(tmp_path / ".env")
    assert parsed["OCI_CONFIG_FILE"] == args.config_file
    assert parsed["APP_TITLE"] == args.app_title
    for path in (tmp_path / ".env", tmp_path / "terraform/terraform.tfvars"):
        assert path.stat().st_mode & 0o777 == 0o600
    tfvars = (tmp_path / "terraform/terraform.tfvars").read_text()
    line = next(
        line for line in tfvars.splitlines() if line.startswith("ssh_public_key_path =")
    )
    assert json.loads(line.split(" = ", 1)[1]) == args.ssh_public_key_path.replace(
        "${", "$${"
    )


@pytest.mark.parametrize(
    "value", ["safe\nENABLE_UNSAFE=true", "safe\rdata", "safe\0data"]
)
def test_config_line_injection_is_rejected(value):
    with pytest.raises(SystemExit, match="line breaks or NUL"):
        config_scalar(value)


@pytest.mark.parametrize("value", ["1\nretention_days = 1", "nan", "inf", "-1"])
def test_nonfinite_or_injected_terraform_numbers_are_rejected(value):
    with pytest.raises(SystemExit, match="positive number"):
        config_number(value, "instance_ocpus")


def test_hcl_templates_are_literal_values():
    assert (
        hcl_scalar('${file("private")}/%{if true}')
        == '"$${file(\\"private\\")}/%%{if true}"'
    )


def test_dotenv_interpolation_markers_are_rejected_before_runtime_expansion():
    with pytest.raises(SystemExit, match="interpolation markers"):
        config_scalar("${UNINTENDED_ENVIRONMENT_VALUE}")


def test_ansible_json_preserves_spaces_quotes_equals_and_boolean_strings(tmp_path):
    key = '/tmp/operator folder/"key"'
    values = variables(
        [
            "access_file=data/customer records.json",
            "audience=client=example",
            "enabled=false",
        ]
    )
    path = tmp_path / "ansible-vars.json"
    write_json(path, values)
    assert json.loads(path.read_text()) == values
    assert path.stat().st_mode & 0o777 == 0o600
    host = inventory("203.0.113.10", key)["doc_review"]["hosts"]["doc-review-app"]
    assert host["ansible_ssh_private_key_file"] == key
    assert values["audience"] == "client=example"
    assert values["enabled"] == "false"


def test_deploy_uses_applied_infrastructure_outputs_instead_of_stale_dotenv(tmp_path):
    root = Path(__file__).resolve().parents[1]
    deployment = (root / "scripts/deploy.sh").read_text()
    fragment = deployment[
        deployment.index(
            "# Infrastructure outputs are authoritative"
        ) : deployment.index('SSH_KEY_PATH="${SSH_PRIVATE_KEY_PATH')
    ]
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"regions": {"runtime_region": "applied-region"}}))
    stub = """terraform() {
      case "$3" in
        compartment_id) printf '%s' 'applied-compartment';;
        bucket_namespace) printf '%s' 'applied-namespace';;
        bucket_name) printf '%s' 'applied-bucket';;
        genai_region) printf '%s' 'applied-genai-region';;
        retention_days) printf '%s' '14';;
        *) return 1;;
      esac
    }
    OCI_REGION=stale-region
    OCI_COMPARTMENT_ID=stale-compartment
    OCI_BUCKET_NAME=stale-bucket
    """
    result = subprocess.run(
        [
            "bash",
            "-c",
            "set -eu\n"
            + stub
            + fragment
            + '\nprintf "%s\\n" "$OCI_REGION" "$OCI_COMPARTMENT_ID" "$OCI_NAMESPACE" "$OCI_BUCKET_NAME" "$GENAI_REGION" "$RETENTION_DAYS"',
        ],
        env={
            "PATH": os.environ["PATH"],
            "ROOT_DIR": str(root),
            "PLATFORM_SUMMARY_PATH": str(summary),
        },
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.splitlines() == [
        "applied-region",
        "applied-compartment",
        "applied-namespace",
        "applied-bucket",
        "applied-genai-region",
        "14",
    ]
