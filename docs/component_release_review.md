# Component and release review

Initial cloud/component review: 2026-11-05. Source/diagram follow-up: 2026-12-29. Versions below identify the dated validated environment, not a claim that every upstream release was adopted. Optional services require their own deployment acceptance.

| Component | Finding and project response | Evidence |
| --- | --- | --- |
| OCI Python SDK | Tested 2.190.0. Model discovery now checks region, CHAT capability, HOSTED/on-demand availability and retirement. The legacy endpoint is only a compatibility fallback. | [SDK releases](https://github.com/oracle/oci-python-sdk/releases), [model discovery](https://docs.oracle.com/en-us/iaas/Content/generative-ai/model-discovery.htm) |
| OCI Generative AI | London discovery and real inference confirmed `cohere.command-a-03-2025`. Model availability is regional and must be rechecked at setup. | [Release notes](https://docs.oracle.com/en-us/iaas/releasenotes/services/generative-ai/) |
| Document Understanding | Real PNG OCR passed. Synchronous request limits remain relevant: 8 MB and 5 pages; upload acceptance alone does not guarantee OCR acceptance. Multilingual 2.0 and generative key-value extraction are additional capabilities, not automatically enabled by this application. | [Limits](https://docs.oracle.com/en-us/iaas/Content/document-understanding/using/limits.htm), [releases](https://docs.oracle.com/en-us/iaas/releasenotes/services/document-understanding/index.htm) |
| Object Storage | Live write/read/delete and lifecycle creation passed. A missing regional service policy caused an initial lifecycle failure; added bucket-scoped root IAM and a propagation wait. IPv6 and other newer networking options do not change this IPv4 baseline. | [Lifecycle prerequisites](https://docs.oracle.com/en-us/iaas/Content/Object/Tasks/usinglifecyclepolicies.htm), [releases](https://docs.oracle.com/en-us/iaas/releasenotes/services/objectstorage/index.htm) |
| Terraform / OCI provider | Tested Terraform 1.15.6 and locked OCI provider 7.32.0; minimum Terraform 1.9 supports cross-variable validation. Time provider 0.14.2 handles IAM propagation. Live default configuration applied successfully. Keep provider upgrades controlled by lock-file review and plans. | [OCI provider](https://registry.terraform.io/providers/oracle/oci/latest) |
| Ansible / Oracle Linux | Tested Ansible 14.5/core 2.21 against Oracle Linux 9 with a Python 3.11 application runtime. Bounded package retries address an observed transient package transaction failure. Instance principals avoid transferring the user's private API key. | [Instance principals](https://docs.oracle.com/en-us/iaas/Content/Identity/Tasks/callingservicesfrominstances.htm) |
| Streamlit | Tested 1.66.1. AppTest paths are now absolute so tests remain stable with current path resolution. Full local suite includes dashboard workflows. | [2026 release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) |
| Events / Functions | Reviewed current release streams, including newer managed code-only Functions options. Retained the existing image-based optional Function; fixed foreign-bucket filtering and overlapping prefixes. This optional deployment was not provisioned in the London validation. | [Events](https://docs.oracle.com/en-us/iaas/releasenotes/services/events/index.htm), [Functions](https://docs.oracle.com/en-us/iaas/releasenotes/services/functions/) |
| FastAPI / OIDC / ODA | Tested FastAPI 0.162 and PyJWT 2.15.1 locally, including default-deny access and evidence checks. ODA, identity provider and API Gateway remain external prerequisites; newer platform features do not constitute configured integration. | [ODA changes](https://docs.oracle.com/en/cloud/paas/digital-assistant/whats-new/), [API Gateway releases](https://docs.oracle.com/en-us/iaas/releasenotes/services/api-gateway/index.htm) |
| Architecture / banners | Four native draw.io pages cover all 23 declared Terraform resources, including conditional resources; 45 source-backed connections after the full-project rebuild. PNG exports and versioned banner/social-preview assets are generated from repository sources. | [Architecture](architecture_flows.md) |

The real deployment validated local-text and OCR processing through GenAI up to mandatory human review, not unattended business approval, enterprise SSO, ODA or optional Functions acceptance. No real customer documents were used. Raw Terraform state, identifiers, credentials and deployment logs remain excluded from Git.

## Maintenance and reproducibility

The corrected remote Python 3.11/3.13 and Terraform checks passed before the automatic Project checks workflow was removed at the maintainer's request. Manual validation remains documented in the README. Linux and macOS provider hashes are recorded in the lock file; readonly provider initialization must not silently change versions or checksums.

The dependency files declare compatible lower bounds, not exact versions or an assertion that every supported minimum was tested. The version table records the environment actually used. Diagram rendering additionally uses `requirements-docs.txt` and the installed draw.io CLI; historical Excalidraw rendering remains separate. Banner SVG/PNG generation uses `scripts/build_banners.py` and reads the portal version from `src/version.py`.

The [publication check](security_notes.md#publication-controls) inspects staged files and source archives for private paths and known secret/OCI-identifier patterns. No credentials, raw validation logs, Terraform state or runtime records belong in the public release.

## 2026-12-29 source follow-up

The November component versions and London results above remain dated evidence. The current follow-up restores the checkout from the same remote, bounds OCR fields within the document-context budget, and strengthens manual publication path/type validation. Prompt traceability advances to `2026-12-29.1`. The processing page, editable draw.io source, PNGs and connection report reflect the shared context budget. No fresh upstream-release, pricing or live cloud validation is implied by this source update.

Local follow-up validation passed 216 tests on Python 3.13 with OCI SDK 2.195.1, Streamlit 1.69.0, Pydantic 2.14.4, FastAPI 0.170.3, PyJWT 2.15.1, pypdf 7.4.2 and pandas 3.1.2. These are observed installed versions, not a new upstream release survey. Terraform constraints and provider lock versions were unchanged.

## Full-project source and deployment review

- Workers, importers, stale cleanup and retention now coordinate through leases until their state changes complete; terminal/deleted cases cannot be reopened by delayed queue deliveries. Intake uses unique staging paths and checks deletion tombstones after downloading.
- Restricted-case preview redaction covers risk cards, recommendations and grouped items. Case-chat evidence text is bounded, and both entry points enforce trimmed question limits. HTTPS identity URL validation is performed before enabling the optional API configuration.
- Deployment uses applied Terraform targets and private JSON inventory/variables. Generated config quotes/escapes operator values, rejects injection/interpolation cases and uses mode `0600`. Migration to instance principals removes only playbook-managed legacy credentials.
- IPv4 ingress validation now rejects noncanonical `/0` forms, not only the literal `0.0.0.0/0`.
- The Streamlit lower bound is 1.48 because the UI uses button/form `width` support documented in the [1.48 API](https://docs.streamlit.io/1.48.0/develop/api-reference/execution-flow/st.form_submit_button). The complete suite was run with installed Streamlit 1.69.0, not against every intermediate version.
- Four editable architecture pages represent all 23 resource declarations and 45 source-backed connections. The ODA response/evidence validation is inside the VM, with an explicit return route through the same external channel.

These are source/local checks. The historical November apply/test/destroy remains the live cloud evidence; optional ODA/Functions acceptance and a new deployed acceptance run were not performed in this follow-up.
