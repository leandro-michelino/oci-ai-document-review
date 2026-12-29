# Repository Review

Contact: Leandro Michelino | ACE | leandro.michelino@oracle.com. In case of any question, get in touch.

Current project version: `v0.8.0`

## 2026-12-29 full-project review

Reviewed runtime processing/storage, queue and retention coordination, UI privacy, the optional case API, setup/deployment configuration, Terraform inputs, Function intake and all maintained documentation. Changes were independently reviewed in runtime, deployment and architecture workstreams, then integrated and tested together.

Confirmed fixes:

- Duplicate and delayed workers cannot reopen non-`UPLOADED` or missing records. Startup failures are recorded before releasing the document lease. Retention and stale-state changes hold that lease through the mutation.
- Importers serialize with an independent intake lease and unique staging files, then recheck current state and discard tombstones under the document lease after downloading. Replayed events cannot recreate discarded cases; staging ownership participates in cleanup.
- Restricted-case risk cards, risk evidence, recommendations, document-class caption and grouped items redact detected PII. Case evidence text shares the configured character budget; question validation trims input and enforces 3–1200 characters. Identity URLs require HTTPS and reject credentials/fragments/whitespace/control characters.
- Runtime deployment targets come from applied Terraform outputs. Private JSON inventory/variables preserve operator values. Generated dotenv/HCL values reject line injection, handle quoting/templates explicitly, and use `0600`; deployment scratch storage is private. Instance-principal migration removes only playbook-managed legacy OCI credentials.
- Terraform rejects noncanonical open IPv4 ranges such as `1.2.3.4/0` by checking the parsed netmask. Provider-free scenarios accepted `/32` and rejected canonical/noncanonical `/0`, malformed CIDR and IPv6.
- Streamlit's declared floor is raised to 1.48 for the width APIs used by the portal. The regression suite ran with installed 1.69.0; intermediate versions were not all tested.
- Rebuilt four editable draw.io pages and inspected all four PNGs. ODA retrieval/response validation stays inside the VM, with an explicit return through the same Gateway/ODA/user. Routing, storage direction and component facts are corrected. Report schema v2 records readable endpoints and relationships. Coverage is 23 declared Terraform resources and 45 source-backed connections, with zero builder layout warnings.

Validation: **258 tests passed** on Python 3.13, including new concurrency, deployment, privacy and semantic architecture regression cases. Ruff, shell syntax, Ansible syntax, Terraform formatting/full configuration validation and dependency consistency passed. The Python suite retains one upstream Starlette/httpx warning; Ansible syntax emits its upstream DSA warning and expected missing-inventory notices.

Updated README, changelog, operations, implementation, security, component, acceptance, cost, Terraform and Function documentation. Historical test counts, cloud results and older diagrams remain clearly dated. No new OCI deployment or external ODA/OIDC/Gateway acceptance was performed; the November cloud evidence remains separate. Automatic GitHub workflows remain removed and private runtime/deployment files remain outside the commit.

## 2026-12-29 context-budget and publication-path corrections

The expected local folder was absent and was restored from remote commit `631bc40`. Repository content was recovered; workstation credentials, runtime records and raw November cloud evidence were not recovered from Git.

New findings and corrections:

- `MAX_DOCUMENT_CHARS` previously truncated extracted text before adding unbounded OCR fields. A single budget now covers text, key/value fields and table counts. Text has priority; unused fields are not rendered after exhaustion. Prompt traceability is `2026-12-29.1`; the fixed text label and prompt instructions remain outside the document budget.
- Manual publication checks now reject absolute/traversal/backslash paths, duplicate normalized archive paths and links. Git index checks accept regular staged blobs only and reject symlinks, submodules and unresolved merge entries. Findings still print paths/categories without matching values.
- Updated README, configuration comments, deployment summary, operational/security/cost/acceptance guides, generator and connection evidence. Regenerated all four native draw.io PNGs and inspected each. Coverage remains 23 declared Terraform resources and 42 source-backed connections.

Validation: **216 tests passed** on Python 3.13. Ruff, dependency consistency, shell syntax, Ansible syntax, local documentation links and diagram/reference/geometry checks passed. The Python suite retains one upstream Starlette/httpx deprecation warning; Ansible reports its upstream DSA deprecation and expected no-inventory syntax-check warnings.

Local dependency versions observed: OCI SDK 2.195.1, Streamlit 1.69.0, Pydantic 2.14.4, FastAPI 0.170.3, PyJWT 2.15.1, pypdf 7.4.2 and pandas 3.1.2. These identify the tested environment and do not assert universal latest versions. Dependency constraints and Terraform infrastructure were unchanged.

No OCI resources were provisioned in this follow-up. November live evidence below predates this prompt update. Automatic GitHub workflows remain removed. Publication is limited to reviewed sources, documentation and diagram assets; secrets, state, logs and runtime files remain excluded.

## 2026-11-05 follow-up content and publication audit

Rechecked all maintained guides, setup/deployment output, examples, package exclusions, architecture references and release notes against the November findings. Updated the implementation, operations, Terraform, Function, ODA, security, cost and acceptance guides. Historical acceptance results, old dashboard images and the former Excalidraw source remain explicitly dated reference material.

- Follow-up local suite: **204 tests passed**, including the new publication checks. Ruff, shell syntax, Ansible syntax and local documentation-link validation passed. The same upstream Starlette/httpx deprecation warning remains.
- Added a manual Git-index/source-archive scanner that reports only paths and finding categories. It checks private paths and recognizable private-key/token/fingerprint/real-OCI-identifier patterns. The scanner complements review; it does not claim to detect every possible sensitive value.
- Expanded Git and deployment-package exclusions for nested private cloud/SSH/configuration directories, credential files, certificates and deployment evidence. Legacy OCI key/config Ansible tasks suppress task/diff output.
- Regenerated banner assets from the application version. Architecture source/PNG coverage checks passed; this documentation follow-up did not change infrastructure topology or provision new resources.
- Refreshed official pricing references. Retrieved numeric rates did not establish a new London quote, so the dated worksheet remains historical and no new billed-cost claim is made.
- Automatic GitHub workflows remain removed. The local test results above are separate from the preceding live apply/test/destroy evidence below.

Publication excludes workstation secrets, runtime data, raw cloud logs, Terraform state and real OCI identifiers. The public examples use placeholders; the private test deployment remains removed.

## 2026-11-05 review and live London validation

Release: v0.8.0. Restored the local checkout from its Git remote; local secrets and former runtime data are not part of repository recovery.

- Local validation: **194 tests passed**, Ruff passed, shell syntax passed, dependency consistency passed. The suite emits one upstream Starlette/httpx deprecation warning.
- At the user's request, removed the automatic Project checks workflow after the corrected remote run passed; validation commands remain available for manual execution.
- Remote validation exposed missing Linux provider content checksums with readonly initialization. Added signed `linux_amd64` and `darwin_arm64` provider hashes using `terraform providers lock`; provider versions and integrity verification remain unchanged.
- Deployment: Terraform 1.15.6, OCI provider 7.32.0, time provider 0.14.2; Oracle Linux 9 / A1 Flex, Python 3.11 runtime. Ansible completed with zero failed or unreachable tasks.
- Target: `uk-london-1`, the explicitly selected `Africa_Team/Leandro.Michelino` compartment. No resources were created in the duplicate compartment.
- Default deployment: 17 managed resources. An initial lifecycle-policy failure exposed a missing regional Object Storage service grant; added a bucket-scoped root policy and propagation wait. A transient package transaction failed once; bounded retries and package lock timeout were added.
- VM authentication: instance principals, exact-instance Dynamic Group, scoped runtime IAM. No user OCI private API key was copied to the VM.
- Live service checks: bucket write/read/delete, Document Understanding API access, and real Cohere Command A inference in London all passed.
- End-to-end synthetic TXT and PNG documents reached `REVIEW_REQUIRED`, with generated reports. TXT used local extraction; PNG used real Document Understanding OCR; both used `cohere.command-a-03-2025`.
- Cleanup: three synthetic test objects were inventoried and deleted from the exclusive validation bucket. The inspected destroy plan contained exactly 17 deletions and no creates or updates; Terraform completed with **17 destroyed**. General bucket `force_destroy` remains disabled. Follow-up verification found an empty Terraform state and confirmed 16 cloud resource/boot-volume lookups as absent or terminated.
- Rebuilt architecture: four editable draw.io pages, all 23 declared Terraform resources represented including optional components, 42 connections linked to source evidence. All PNGs were rendered and visually checked. Refreshed README banner and social-preview assets.
- Optional Events/Functions, ODA, API Gateway and external OIDC were **not provisioned** in this live run. Local tests and source review do not establish their deployed acceptance. The portal remains an MVP requiring identity-aware access and operational controls before production.

Raw deployment logs, Terraform state, resource identifiers and test data stay under ignored `.deploy/`; no credentials or tenancy-specific state are included in this release. The older review below is historical evidence.

## Scope

This review covers the Streamlit app, worker queue, OCI clients, metadata store, report generation, Terraform, Ansible deployment, setup wizard, tests, documentation, and architecture assets.

## Local review: 2026-10-26

The existing 146 tests passed before changes. Additional regression tests found gaps outside that coverage. Corrections address:

- Atomic metadata replacement and local filesystem locking around mutations, including between separate portal/timer processes. Worker checkpoints update processing fields without replacing reviewer comments, assignment, feedback, or audit history.
- Document-ID validation, containment of metadata paths, and matching the stored identity to its filename.
- Retryable local source preservation when processor initialization or executor submission fails. A failed record with a worker still registered in the current process cannot be retried or discarded. Decisions require a completed review state.
- Legacy timestamps without timezone information in stale-job cleanup.
- Default denial for malformed ACL structures, required OIDC expiration and identity claims, asymmetric signature algorithms, bounded JWKS refresh behavior, and a controlled HTTP 503 when case-chat generation fails.
- Redaction of detected PII in restricted-case chat evidence, including analysis and reviewer comments.
- OCR for the full document when a PDF contains pages without meaningful embedded text, avoiding partial review of mixed text/scanned documents. This can increase OCR use for text PDFs containing blank or very short pages.
- Rejection of zero Document Understanding attempts, which previously skipped the service call entirely.
- Deployment packaging from explicit source paths, excluding runtime data, local ACLs, deletion tombstones, workstation output, Terraform state/plans, keys, and symlinks. Optional case-chat deployment settings now load from `.env` while preserving environment overrides.
- Automated Python tests, lint checks, and shell syntax checks in GitHub Actions.

Local verification: **177 tests passed**, including 31 added regression cases. Static checks, Terraform formatting and configuration validation, Ansible syntax validation, shell syntax validation, and release-archive content checks also passed. Regression tests use synthetic files and OCI/provider doubles; no cloud resources were changed. The new GitHub Actions workflow has been configured locally and has not been run on GitHub during this review.

Limits: live OCI OCR/GenAI, IAM authorization, OIDC-provider integration, deployment, and browser acceptance against a deployed VM were not exercised. The portal remains an unauthenticated MVP requiring the access controls described in `security_notes.md`. PII detection is heuristic, citation checks validate citation IDs rather than factual entailment, sensitive retention overrides apply locally, and Object Storage lifecycle remains governed by its separate Terraform policy. Filesystem locking targets the supported macOS development and Linux VM environments; this is not a distributed worker queue. Active-worker retry/discard protection uses the current process registry.

## Current Hygiene State

- Tracked files are limited to source code, tests, Terraform, Ansible, setup scripts, documentation, the compliance seed catalog, and architecture assets.
- Runtime files are intentionally ignored: `.env`, `.deploy/`, `.venv/`, Terraform state/tfvars, local metadata, reports, uploads, deletion tombstones, caches, logs, and private key material.
- The rendered architecture image now lives with its editable Excalidraw source under `docs/assets/` instead of the repository root.
- `CHANGELOG.md` is the single source of truth for release history; the duplicate `docs/release_notes.md` file was removed.
- `README.md` is the concise front door. Deep operating detail stays in `docs/platform_usage.md`, `docs/implementation_guide.md`, `docs/security_notes.md`, `docs/cost_estimate.md`, and `docs/architecture_flows.md`.

## Recent Cleanup

- Moved `Architecture.png` to `docs/assets/oci-ai-document-review-architecture.png` and updated README plus architecture-flow references.
- Kept the rendered architecture PNG tracked while continuing to ignore generated SVG exports.
- Replaced the cumulative repository-review changelog with this shorter current-state hygiene note.
- Removed duplicate release notes from `docs/` so version history is maintained in one tracked file.
- Removed local generated deployment archives, temporary Ansible inventory, local runtime metadata, local generated reports, uploaded working copies, and Terraform plugin cache from the workstation.
- Kept local `.env`, `terraform/terraform.tfvars`, and Terraform state files out of Git. Those files are deployment inputs/state and should not be committed.
- Added the Reviewed archive page and upload-preview rendering regression coverage without introducing new tracked runtime artifacts.
- Reset the browser Upload form after a successful queue operation, with test coverage that the uploader key changes and only upload-specific form values are cleared.

## Configuration Review

- Setup normalizes automatic-intake Object Storage prefixes as relative paths.
- Terraform rejects empty, absolute, or parent-directory event-intake prefixes.
- Terraform rejects open ingress such as `0.0.0.0/0` and validates network CIDRs, OCPU count, memory size, retention days, automatic-intake tenancy OCID, and Function image requirements.
- The optional object-intake Function dynamic group is scoped to the deployed Function OCID, and its object policy is scoped to the configured project bucket.
- The Object Storage lifecycle policy deletes only `documents/` objects, leaving the compliance knowledge base under `compliance/` untouched.
- The failed-document discard control targets only the portal-managed `documents/<document-id>/...` object, retains a local audit tombstone, and never deletes external `incoming/` objects.

## Verification

Run before committing or deploying:

```bash
.venv/bin/ruff check .
.venv/bin/pytest
terraform -chdir=terraform fmt -check -diff
terraform -chdir=terraform validate
ansible-playbook --syntax-check ansible/playbook.yml
```

For live OCI deployment, `git push` is not enough. Run `./setup.sh --deploy-only` or `./scripts/deploy.sh` from the repo root, then verify the VM service and portal URL.
