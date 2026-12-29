#!/usr/bin/env python3
"""Write private JSON inputs for Ansible without shell/INI value reparsing."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def write_json(path: Path, value: dict) -> None:
    with path.open("w", encoding="utf-8") as stream:
        os.fchmod(stream.fileno(), 0o600)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def inventory(public_ip: str, ssh_key_path: str) -> dict:
    return {
        "doc_review": {
            "hosts": {
                "doc-review-app": {
                    "ansible_host": public_ip,
                    "ansible_user": "opc",
                    "ansible_ssh_private_key_file": ssh_key_path,
                    "ansible_ssh_common_args": "-o StrictHostKeyChecking=accept-new",
                }
            }
        }
    }


def variables(pairs: list[str]) -> dict[str, str]:
    result = {}
    for pair in pairs:
        name, separator, value = pair.partition("=")
        if not separator or not name.isidentifier():
            raise ValueError("Deployment variables must be named key=value pairs.")
        if name in result:
            raise ValueError("Duplicate deployment variable.")
        result[name] = value
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["inventory", "variables"])
    parser.add_argument("destination", type=Path)
    parser.add_argument("values", nargs="+")
    args = parser.parse_args()
    if args.kind == "inventory":
        if len(args.values) != 2:
            parser.error("Inventory requires the public IP and SSH key path.")
        value = inventory(*args.values)
    else:
        value = variables(args.values)
    write_json(args.destination, value)


if __name__ == "__main__":
    main()
