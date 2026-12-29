"""Publication checks use constructed synthetic markers, never real credentials."""

import pytest
import io
import tarfile

from scripts.check_publication import archive_findings, findings, main


@pytest.mark.parametrize(
    "name", [".env", "src/.aws/credentials", "docs/secrets.json", "data/uploads/a.txt"]
)
def test_private_paths_are_rejected(name):
    assert findings(name, b"synthetic")


@pytest.mark.parametrize(
    "marker",
    [
        b"-----BEGIN " + b"PRIVATE KEY-----",
        b"ghp_" + b"A" * 36,
        b"AKIA" + b"B" * 16,
        b":".join([b"ab"] * 16),
        b"ocid1.compartment.oc1.." + b"a" * 64,
    ],
)
def test_credential_and_real_identifier_patterns_are_rejected(marker):
    assert findings("docs/example.txt", marker)


def test_safe_examples_and_documentation_are_allowed():
    assert (
        findings(
            ".env.example",
            b"OCI_COMPARTMENT_ID=ocid1.compartment.oc1..exampleproject",
            allow_env_example=True,
        )
        == []
    )
    assert (
        findings("terraform/terraform.tfvars.example", b'region = "your-region"') == []
    )
    assert findings("docs/security_notes.md", b"Use instance principals.") == []


@pytest.mark.parametrize(
    "name", ["../safe.txt", "/tmp/safe.txt", "docs/../../safe.txt", r"docs\safe.txt"]
)
def test_unsafe_archive_paths_are_rejected(name):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        member = tarfile.TarInfo(name)
        member.size = 4
        archive.addfile(member, io.BytesIO(b"safe"))
    data.seek(0)
    with tarfile.open(fileobj=data, mode="r:gz") as archive:
        problems, count = archive_findings(archive)
    assert count == 1
    assert (name, "unsafe publication path") in problems


def test_duplicate_archive_paths_and_links_are_rejected():
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        for name in ["docs/safe.txt", "./docs/safe.txt"]:
            member = tarfile.TarInfo(name)
            archive.addfile(member, io.BytesIO())
        member = tarfile.TarInfo("docs/link")
        member.type = tarfile.SYMTYPE
        member.linkname = "../outside"
        archive.addfile(member)
    data.seek(0)
    with tarfile.open(fileobj=data, mode="r:gz") as archive:
        problems, _ = archive_findings(archive)
    assert ("./docs/safe.txt", "duplicate archive member") in problems
    assert ("docs/link", "non-regular archive member") in problems


@pytest.mark.parametrize(
    "mode,stage", [("120000", "0"), ("160000", "0"), ("100644", "2")]
)
def test_index_links_submodules_and_merge_conflicts_block_publication(
    monkeypatch, capsys, mode, stage
):
    monkeypatch.setattr("sys.argv", ["check_publication.py"])

    def index_entries(command, **kwargs):
        assert command[:3] == ["git", "ls-files", "--stage"]
        return f"{mode} {'a' * 40} {stage}\tdocs/candidate\0".encode()

    monkeypatch.setattr(
        "scripts.check_publication.subprocess.check_output", index_entries
    )
    assert main() == 1
    assert "BLOCKED: docs/candidate:" in capsys.readouterr().err
