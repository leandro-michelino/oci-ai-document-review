"""Validate native diagram references, source coverage and explicit connector geometry."""

import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def test_all_native_pages_have_valid_connectors_and_cover_terraform():
    root = ET.parse(
        ROOT / "docs/assets/oci-ai-document-review-architecture.drawio"
    ).getroot()
    report = json.loads((ROOT / "docs/architecture_connections.json").read_text())
    assert report["schema_version"] == 2
    declared = set()
    for path in (ROOT / "terraform").glob("*.tf"):
        declared.update(
            f"{kind}.{name}"
            for kind, name in re.findall(
                r'resource\s+"([^"]+)"\s+"([^"]+)"', path.read_text()
            )
        )
    represented = set()
    pages = root.findall("diagram")
    assert len(pages) == 4
    assert len({p.get("id") for p in pages}) == 4
    for page, page_report in zip(pages, report["pages"], strict=True):
        cells = page.findall(".//mxCell")
        byid = {c.get("id"): c for c in cells}
        assert len(cells) == len(byid)
        edges = [c for c in cells if c.get("edge") == "1"]
        assert len(edges) == len(page_report["connections"])
        assert page_report["layout_warnings"] == []
        for cell in cells:
            represented.update(cell.get("resourceRefs", "").split())
        for edge in edges:
            assert edge.get("source") in byid and edge.get("target") in byid
            assert edge.get("sourceEvidence")
            for name in re.findall(
                r"(?:src|terraform|functions|docs|oda|ansible)/[\w./-]+\.(?:py|tf|md|yaml|yml)",
                edge.get("sourceEvidence"),
            ):
                assert (ROOT / name).is_file(), name
        byedge = {c["id"]: c for c in page_report["connections"]}
        for edge in edges:
            evidence = byedge[edge.get("id")]
            assert evidence["source_label"] and evidence["target_label"]
            assert evidence["relationship_type"] in {"plain", "solid", "dashed"}
            for end in ("source", "target"):
                assert (
                    evidence[f"{end}_resources"]
                    == byid[edge.get(end)].get("resourceRefs", "").split()
                )
    assert represented == declared == set(report["declared_resources"])
    assert report["unrepresented_resources"] == []


def test_network_associations_and_route_next_hops_match_terraform():
    report = json.loads((ROOT / "docs/architecture_connections.json").read_text())
    connections = next(p for p in report["pages"] if p["id"] == "network")[
        "connections"
    ]
    required = {
        ("oci_core_subnet.public", "oci_core_route_table.public", "plain"),
        ("oci_core_subnet.public", "oci_core_security_list.public", "plain"),
        ("oci_core_subnet.private", "oci_core_route_table.private", "plain"),
        ("oci_core_subnet.private", "oci_core_security_list.private", "plain"),
        ("oci_core_route_table.public", "oci_core_internet_gateway.app", "solid"),
        ("oci_core_route_table.private", "oci_core_nat_gateway.app", "solid"),
        ("oci_core_route_table.private", "oci_core_service_gateway.app", "solid"),
    }
    actual = {
        (source, target, c["relationship_type"])
        for c in connections
        for source in c["source_resources"]
        for target in c["target_resources"]
    }
    assert required <= actual
    assert (
        "oci_core_route_table.public",
        "oci_core_service_gateway.app",
        "solid",
    ) not in actual


def test_oda_validation_runs_inside_vm_and_has_a_complete_response_path():
    root = ET.parse(
        ROOT / "docs/assets/oci-ai-document-review-architecture.drawio"
    ).getroot()
    page = next(p for p in root.findall("diagram") if p.get("id") == "case-assistant")
    cells = {c.get("id"): c for c in page.findall(".//mxCell")}
    validation = next(
        c for c in cells.values() if "FastAPI response validation" in c.get("value", "")
    )
    assert "Compute VM" in cells[validation.get("parent")].get("value")
    report = json.loads((ROOT / "docs/architecture_connections.json").read_text())
    connections = next(p for p in report["pages"] if p["id"] == "case-assistant")[
        "connections"
    ]
    model_reply = next(
        c for c in connections if c["value"] == "Model answer returned to API"
    )
    assert model_reply["target"] == validation.get("id")
    reply = next(c for c in connections if c["source"] == validation.get("id"))
    assert reply["relationship_type"] == "dashed"
    assert "Same private Gateway" in reply["target_label"]
    oda = next(c for c in connections if c["source"] == reply["target"])
    assert "Same ODA skill" in oda["target_label"]
    user = next(c for c in connections if c["source"] == oda["target"])
    assert user["target_label"] == "Same authenticated user"


def test_explicit_connector_segments_are_orthogonal():
    root = ET.parse(
        ROOT / "docs/assets/oci-ai-document-review-architecture.drawio"
    ).getroot()
    for page in root.findall("diagram"):
        byid = {c.get("id"): c for c in page.findall(".//mxCell")}

        def geometry(identifier):
            cell = byid[identifier]
            g = cell.find("mxGeometry")
            x, y, w, h = (
                float(g.get(key, "0")) for key in ("x", "y", "width", "height")
            )
            parent = cell.get("parent")
            if parent not in {None, "0", "1"}:
                px, py, _, _ = geometry(parent)
                x += px
                y += py
            return x, y, w, h

        for edge in byid.values():
            points = edge.findall('./mxGeometry/Array[@as="points"]/mxPoint')
            if not points:
                continue
            style = dict(
                item.split("=", 1)
                for item in edge.get("style").split(";")
                if "=" in item
            )
            anchors = []
            for end, port in (("source", "exit"), ("target", "entry")):
                x, y, w, h = geometry(edge.get(end))
                anchors.append(
                    (x + float(style[port + "X"]) * w, y + float(style[port + "Y"]) * h)
                )
            route = [
                anchors[0],
                *[(float(p.get("x")), float(p.get("y"))) for p in points],
                anchors[1],
            ]
            for a, b in zip(route, route[1:]):
                assert abs(a[0] - b[0]) < 0.1 or abs(a[1] - b[1]) < 0.1, (
                    page.get("id"),
                    edge.get("value"),
                    a,
                    b,
                )
