# Platform Usage Guide

This guide explains how to deploy, operate, and use the OCI AI Document Review Portal from a local laptop.

Contact: Leandro Michelino | ACE | leandro.michelino@oracle.com. In case of any question, get in touch.

Current project version: `v0.8.0`

The repository does not include GitHub Actions or CI deployment workflows. Terraform and Ansible are run locally from your laptop with your existing OCI config and policies.

## What The Platform Deploys

```text
Local laptop
  |
  | Terraform
  v
OCI infrastructure
  - Object Storage bucket
  - VCN
  - Public subnet
  - Private subnet
  - Public security list
  - Private security list
  - Public route table
  - Private route table
  - Internet Gateway
  - NAT Gateway
  - Service Gateway
  - Compute VM
  - VM Dynamic Group and scoped runtime IAM policy
  - Bucket lifecycle rule and regional service IAM policy
  - IAM propagation wait

Local laptop
  |
  | Ansible
  v
Compute VM
  - Python runtime
  - Streamlit app
  - background worker pool
  - systemd service
  - runtime .env
  - Instance-principal authentication by default; local profile used for Terraform
  - local JSON metadata, workflow history, and Markdown reports
```

No NSGs are used. Access is controlled with security lists.

## Local Files

These files stay on your laptop and must not be committed:

```text
.env
.deploy/
terraform/terraform.tfvars
terraform/terraform.tfstate
terraform/terraform.tfstate.backup
```

The repository includes safe examples and safe tracked configuration:

```text
.env.example
terraform/.terraform.lock.hcl
terraform/terraform.tfvars.example
```

The deploy archive excludes local-only files and directories:

```text
.git/
.env
.env.*
.oci/
.deploy/
.venv/
.pytest_cache/
.ruff_cache/
*/__pycache__/
*.pyc
.DS_Store
._*
terraform/terraform.tfvars
terraform/*.tfvars
terraform/*.tfvars.json
terraform/terraform.tfstate*
*.pem
*.key
id_rsa*
oci_api_key*
data/metadata/*.json
data/reports/*.md
data/uploads/*
data/deleted/*.json
```

Ansible also scrubs local-only files after unpacking. It writes the runtime `.env` under `/opt/oci-ai-document-review` and uses instance principals by default. OCI config and private-key files are created only in explicit legacy `--vm-api-key-auth` mode.

## First-Time Setup

For a new end-to-end deployment, run:

```bash
./setup.sh
```

The root setup script creates or refreshes `.venv`, installs dependencies, runs the guided setup wizard, validates the repository, applies Terraform, deploys with Ansible, waits for the Streamlit port, and prints the ready-to-use portal URL.

Useful modes:

```bash
./setup.sh --configure-only
./setup.sh --deploy-only
./setup.sh --skip-checks
```

Manual setup is also available. Create a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Run the guided setup wizard:

```bash
python scripts/setup.py
```

The wizard asks for the required customer values and writes local `.env` plus `terraform/terraform.tfvars`. It validates your OCI profile, validates required OCIDs, checks subscribed regions, discovers the Object Storage namespace, normalizes ingress CIDR values, asks for the retention period, and probes OCI Generative AI before asking you to choose a model. Retention defaults to 30 days.

For a repeatable install, pass values explicitly:

```bash
python scripts/setup.py \
  --compartment-id ocid1.compartment.oc1..exampleproject \
  --parent-compartment-id ocid1.compartment.oc1..exampleparent \
  --home-region your-home-region \
  --runtime-region your-runtime-region \
  --allowed-ingress-cidr 203.0.113.10/32 \
  --retention-days 30
```

The setup wizard:

```text
1. Reads your local OCI config.
2. Validates required compartment OCIDs.
3. Fetches subscribed OCI regions.
4. Separates runtime region from GenAI region selection.
5. Discovers the Object Storage namespace.
6. Probes each region for active OCI Generative AI chat models.
7. Shows only supported GenAI regions for this app.
8. Writes a supported Cohere chat model id.
9. Writes RETENTION_DAYS and Terraform retention_days.
10. Optionally writes OCI Events and Functions intake settings.
11. Writes local .env and terraform/terraform.tfvars.
```

Deployment identity and lifecycle controls:

| Setting | Default | Purpose |
| --- | --- | --- |
| `enable_instance_principal` | `true` | Match only the deployed VM and grant scoped bucket/AI access. |
| `create_lifecycle_service_policy` | `true` | Create the required regional Object Storage service policy in the tenancy root. Requires root IAM authority. |
| `iam_propagation_wait_seconds` | `60` | Wait before installing the lifecycle rule; increase up to 600 when needed. |
| `resource_prefix` | `doc-review` | Resource-name prefix; use a unique value and separate Terraform state for isolated validation. |

Setup `--existing-lifecycle-service-policy` keeps an administrator-managed service grant. Setup `--vm-api-key-auth` explicitly enables legacy key transfer; leave it unset for instance principals. The local `.env` still uses the laptop profile for local development and deployment.

If setup cannot discover your current public IP, it stops instead of writing an open ingress CIDR. Re-run it with `--allowed-ingress-cidr` set to a trusted CIDR such as your current public IP with `/32`. If you pass a single host IP, setup normalizes it to `/32`. Explicit open ingress such as `0.0.0.0/0` is rejected.

## Deploy From Laptop

Run:

```bash
./setup.sh --deploy-only
```

GitHub is not the live deployment target. Committing and pushing source changes preserves them in the remote repository, but the running portal changes only after this local deployment script builds a new release archive, copies it to the VM, and restarts the `oci-ai-document-review` service. `./setup.sh --deploy-only` is the recommended wrapper; it validates first and then calls `./scripts/deploy.sh`.

The deploy script:

```text
1. Packages the app.
2. Excludes source-control metadata, local-only secrets, caches, tfvars, state, metadata, and upload files.
3. Runs terraform init.
4. Runs terraform apply.
5. Writes a temporary local Ansible inventory in .deploy/.
6. Waits for SSH on the Terraform-created VM.
7. Installs required Ansible collections.
8. Runs ansible/playbook.yml.
9. Scrubs accidental local-only files from the VM release tree.
10. Writes runtime .env; config/key files only in explicit legacy mode.
11. Restarts the systemd service.
12. Verifies the public portal URL from the laptop.
13. Prints a structured end-to-end deployment summary.
```

For a code-only redeploy, Terraform should normally show `No changes`; the important app update happens in the Ansible tasks named `Unpack app release` and `Start portal service`.

## Terraform Outputs

After deployment:

```bash
cd terraform
terraform output
terraform output platform_summary
```

Important outputs:

```text
streamlit_url
  Browser URL for the portal.

ssh_command
  Command to connect to the VM.

ssh_private_key_path
  Terraform-resolved private key path used by deploy.sh for Ansible unless SSH_PRIVATE_KEY_PATH overrides it.

bucket_name
  Object Storage bucket for uploaded documents.

runtime_oci_auth
  instance_principal by default; config_file only after explicit legacy opt-in.

automatic_processing_enabled
  Whether Terraform enabled Object Storage Events and OCI Functions intake.

event_intake_incoming_prefix
  Object prefix external systems upload to for automatic intake.

event_intake_queue_prefix
  Object prefix where the Function writes queue markers for the VM.

retention_days
  Days to keep VM-local data and uploaded Object Storage document objects.

genai_region
  OCI Generative AI region discovered and selected by setup.

vcn_id
  VCN created for the portal.

public_subnet_id
  Subnet used by the Streamlit VM.

private_subnet_id
  Private subnet used by optional Functions; reserved when intake is disabled.

internet_gateway_id
  Public route path for the Streamlit VM.

nat_gateway_id
  Private subnet outbound internet path.

service_gateway_id
  Private access path to Oracle Services Network.
```

## Ansible Output

At the end of the playbook, Ansible prints:

```text
Portal URL
SSH command
Remote app directory
Systemd service name
Service status command
Log command
Restart command
Runtime config location
Metadata directory
Reports directory
```

The same information is also printed by `scripts/deploy.sh`.

The deploy script also writes `.deploy/platform_summary.json` from Terraform output so operators have a local machine-readable record of the deployed infrastructure.

## Using The Portal

Open the `streamlit_url` output in your browser.

Before processing customer documents, go to `Settings` and run `OCI Preflight`.

The preflight performs real runtime checks:

```text
Object Storage
  - Reads bucket metadata.
  - Uploads a temporary object.
  - Reads the object back.
  - Deletes the temporary object.

Document Understanding
  - Calls the service API with the configured compartment.

Generative AI
  - Sends a short prompt to the configured Cohere chat model.
```

Recommended processing flow:

```text
1. Open the portal.
2. Go to Upload.
3. Choose document type:
   Auto-detect, CONTRACT, INVOICE, COMPLIANCE, TECHNICAL_REPORT, or GENERAL.
4. Upload one to five PDFs, images, or text-native files such as TXT, Markdown, CSV, JSON, XML, HTML, LOG, YAML, or YML.
5. If more than one file is selected, enter an Expense name or reference. The app requires it for multi-file uploads and stores it on every file in that upload.
6. Click Queue Document or Queue Documents. After a successful queue, the portal clears the selected files, document type, expense/reference, and notes for the next submission.
7. The portal validates file count, required expense name or reference, extension, empty-file state, configured size limit, and PDF page-count warning before queueing.
8. The portal saves the local working copies and queues one document record per file.
9. Choose the next action shown by the app:
   View Dashboard, Open Actions, or Upload Another. After a document is approved or rejected, use Reviewed from the sidebar to revisit the closed decision.
10. Use Dashboard to watch the queue while the worker pool runs the live steps:
   Object Storage upload, local text extraction for text-native files and PDFs with selectable text, Document Understanding only for images or scanned/image-only PDFs, automatic limit-safe OCR chunks for scanned PDFs above OCI's synchronous request limits, DU text-only OCR fallback when rich extraction fails, GenAI analysis, compliance knowledge-base lookup, compliance risk overlay, metadata/report save.
11. Use Dashboard to scan Ready, Processing, Failed, and Reviewed tabs. Individual files and multi-file uploads appear in the same compact selectable tables; multi-file uploads stay grouped under their shared Expense name or reference as one group row with file count, stage summary, action, risk, confidence, SLA, owner, and a details hint. Active rows show how long they have been working, and abandoned stale runs without a live worker lease are marked failed automatically during Dashboard refresh. Use the Status filter to narrow the queue to Approved, Rejected, Reviewed, Failed, Processing, Needs decision, Compliance review, Fix and retry, or Retry planned.
12. Select a file or group row and click Review selected. Group rows open the best next actionable file first, preferring compliance review and approval work before retry, active, or reviewed records.
13. Use the Actions page to review the selected-file summary. Open linked files, source document, workflow, analysis, lifecycle, extracted text, and downloads only when needed.
14. Correct the document type from the top Decision panel if the detected label needs adjustment.
15. Approve or reject the review from the top Decision panel. Rejections require comments.
16. Open the `Workflow, notes, retry, and audit` expander to set the workflow status, assignee, and SLA due date.
17. Use Reviewed to search approved and rejected documents, filter by decision, and open the stored record for audit context.
18. Add workflow comments when the reviewer needs extra context or follow-up.
19. For failed documents, use Retry Processing to create a child processing run from the preserved local working copy.
20. To permanently remove a failed upload, use `Discard Failed Document` and type the exact document ID when prompted. The button explains the missing confirmation if it is clicked too early. After confirmation, it deletes only the portal-managed Object Storage copy and local working artifacts, then retains a local deletion tombstone in `data/deleted` for audit. If Object Storage deletion fails, the local recovery copy remains. It does not delete an external intake object, and it is unavailable while a document is still processing.
21. Inspect the audit trail and retry history in the same Workflow expander.
22. Use `AI quality feedback` to flag an incorrect classification, extracted field, summary, risk, recommendation, or missing-information item. The feedback is auditable and appears in regenerated reports.
23. Open the AI review summary expander to review the executive summary, key points, receipt or invoice items and services, risks, recommendations, and supporting details when the decision needs deeper analysis.
24. Download Markdown or JSON results from the Downloads section when the document is not restricted.
```

Processing fails clearly if a required live service step fails. For example, if local extraction and Document Understanding OCR return no extractable text, the app records a failed status instead of sending empty content to GenAI.

Workflow data is stored in the same local JSON metadata record as the processing result. The app records assignee, SLA due date, workflow status, comments, audit events, parent document id for retry children, retry count, and retry history. This phase intentionally keeps the MVP on local JSON metadata; it does not introduce database persistence, user authentication, or role-based approval routing.

Future phase option: add a customer document chatbot that answers read-only questions from the same workflow data. The assistant can answer questions such as `What is the status of my file?`, `Why was it rejected?`, `Who is reviewing it?`, `When is the SLA due?`, or `What do I need to retry?`. It should retrieve from document metadata, audit events, workflow comments, reports, extracted summaries, and approval decisions, then answer with the relevant document id and next step. It should not change review state or expose documents outside the authenticated customer context.

Scanned PDFs and PDFs made from images rely on OCR. They are slower than PDFs with selectable text because Document Understanding must read page pixels. The app first tries rich OCR/table/key-value extraction, then falls back to text-only OCR if the rich mode fails. Scanned PDFs above OCI's synchronous request limits are split into temporary chunks and merged before GenAI analysis. Chunk object names keep the original file stem and add `_1`, `_2`, and so on, for example `Receipt_21Apr2026_112647_1.pdf`, so logs and temporary Object Storage activity remain understandable. Use clear, upright scans and keep files below `MAX_UPLOAD_MB`. Deployed Streamlit is started with the same value through `--server.maxUploadSize`, so the browser uploader and app validation agree. Password-protected, very large, low-resolution, single-page files above the synchronous OCR size limit, or heavily compressed image PDFs may still return little text or fail.

Expense-like documents are checked against the curated compliance knowledge base after GenAI analysis. The default Object Storage object is `compliance/public_sector_entities.csv`, seeded from the bundled `data/compliance/public_sector_entities.csv` file if the object is missing. The check uses extracted text, file name, business reference, notes, and selected AI fields. Matching public-sector entities or cues add a `Public-sector expense compliance review` note, route the document to `Compliance review` in Actions, and show the risk with severity-labeled badges such as `Risk Small`, `Risk Medium`, and `Risk High`. The catalog uses `LOW`, `MEDIUM`, and `HIGH` values so routine public-service fees can be lower severity, generic public-sector cues can be medium severity, and public officials, facilitation payments, political contributions, sanctions, conflicts of interest, or sole-source exceptions can be high severity. Treat this as a reviewer-routing control, not as a final compliance determination.

To update the MVP knowledge base manually, edit a CSV with this schema:

```text
entity_name,aliases,country,type,risk_level,source,source_date,notes
```

Then upload it to the configured private bucket object:

```text
compliance/public_sector_entities.csv
```

Keep `source` and `source_date` populated so the risk evidence remains auditable. Do not use live internet search as the compliance authority for this MVP.

Document Understanding calls are bounded by runtime settings:

```text
DOCUMENT_AI_TIMEOUT_SECONDS=180
DOCUMENT_AI_RETRY_ATTEMPTS=2
STALE_PROCESSING_MINUTES=12
MAX_PARALLEL_JOBS=5
```

Uploads are queued into a background worker pool. The browser returns immediately after submission, and workers process up to `MAX_PARALLEL_JOBS` documents at the same time. If an abandoned processing run remains active beyond the stale window without a live worker lease, the app marks it as `FAILED` with a retry message.

## Review Workflow

The portal requests a human action after a document is processed.

```text
Upload
  - Accepts up to five files per submission.
  - Requires an expense name or reference when more than one file is selected.
  - Saves each upload and creates one initial metadata record per file.
  - Stores the shared expense name or reference on each record so Dashboard and Actions can keep the files together.
  - Queues the document in the background worker pool.
  - Asks for the next action:
    View Dashboard, Open Actions, or Upload Another.

Dashboard
  - Shows Total, Ready, Processing, and Failed metrics.
  - Shows the next document that needs a human or operational action.
  - Provides search across document name, reference, status, action, and summary.
  - Provides Upload and Actions shortcuts for common navigation.
  - Shows individual files in compact selectable tables instead of stacked vertical cards.
  - Keeps multi-file uploads together as expense/reference group rows inside each phase queue table.
  - Gives file rows and group rows the same `Review selected` action instead of separate group cards.
  - Opens the best next actionable file first when a multi-file group row is selected.
  - Shows elapsed working time for active processing rows.
  - Shows Ready, Processing, Failed, and Reviewed as tabs below one search and status-filter area.
  - Opens selected files in Actions from the compact table `Review selected` action.
  - Keeps the route in the browser URL with `?page=Dashboard`.
  - Refreshes Dashboard components every three seconds with a Streamlit fragment instead of full browser reloads, and shows the last refresh time plus a manual Refresh Status control.
  - Marks abandoned stale records without a live worker lease as failed during refresh so stuck uploads do not remain in Processing forever.

Actions
  - Polls the selected document every second while open, so a background processing status change becomes visible without navigating away or manually reloading. Reviewer draft fields use session state and remain available across the refresh.
  - Includes a compact Status filter for All, Needs decision, Needs fix, Processing, and Reviewed. Selecting Needs fix narrows the available files to failed documents only and selects a matching file, keeping the selector and review detail synchronized. The optional Document group selector appears only when related multi-file expense/reference groups exist.

Reviewed
  - Appears as a dedicated sidebar page after Actions.
  - Counts approved and rejected documents separately from open Actions work.
  - Shows reviewed metrics plus search and Approved/Rejected filters.
  - Opens closed records with `Open selected` for audit and follow-up context.

ERP handoff
  - The architecture diagram reserves a downstream handoff step after Actions review.
  - Intended targets include SAP, Oracle Fusion, or another finance-system API.
  - The current MVP does not post approved records into ERP; this is the integration slot for a future connector or approval export.

Automatic Object Storage intake
  - Enable with `enable_automatic_processing = true` and an OCIR image URI for `functions/object_intake`.
  - Keep `tenancy_id` populated so Terraform can create the Function dynamic group.
  - Keep incoming and queue prefixes as relative Object Storage prefixes; setup normalizes them and Terraform rejects empty, absolute, or parent-directory values.
  - Upload external documents to `incoming/<expense-name-or-reference>/<file>` or `incoming/<file>`.
  - OCI Events invokes the Function for Object Storage create events in the bucket.
  - The Function writes queue markers under `event-queue/`; it does not process documents directly.
  - The VM imports markers through `oci-ai-document-review-event-intake.timer` and sends files through the normal worker queue, Dashboard, and Actions flow.

### Validate Events and Functions from a laptop

Use this operator test after automatic processing has been deployed and before
relying on the VM timer in an unattended pilot. It validates the actual cloud
event path while keeping diagnosis on the laptop:

```bash
set -a; source .env; set +a
oci os object put \
  --bucket-name "$OCI_BUCKET_NAME" \
  --file output/pdf/01_synthetic_invoice.pdf \
  --name incoming/validation/01_synthetic_invoice.pdf

.venv/bin/python scripts/poll_event_queue.py --limit 10
```

Expect `event_intake imported=1 skipped=0 failed=0`, then verify the new item
in Dashboard and Actions. The VM is not a technical prerequisite for this
one-off importer test. It is required for the standard always-on deployment,
where the systemd timer polls `event-queue/` while the laptop is off. The
repository's normal Terraform deployment creates both the VM and optional event
resources; a Function-only environment is a separate infrastructure choice.

Actions
  - Prioritizes documents that need approval, rejection, or failed-processing follow-up.
  - Shows Document group only for related multi-file expense/reference work, so single-file reviews start directly with the status filter and file selector.
  - Labels the selector as `Selected file for review` and includes file name, document ID, expense/reference, stage, and upload time in each option.
  - Repeats the selected file name, document ID, linked-file count, workflow state, SLA, and risk/action badges in a compact summary above the review controls.
  - Keeps linked files for the same Expense name or reference inside a collapsed expander.
  - Aggregates each multi-file expense/reference group inside that expander with file count, files needing decision, files needing fix, total extracted items/services, total risks, and Items / Services by file when line items exist.
  - Shows the AI review summary before the Decision panel so reviewers see the summary, key points, line items, risks, and recommendations before approving or rejecting.
  - Places the Decision panel near the top of the page after the AI summary so reviewers can correct the type, approve, or reject without scrolling through source files or full analysis details first.
  - Shows a `Download Doc for Review` button when the VM still has the local working copy.
  - Keeps Workflow, notes, retry, guarded failed-document discard, retry history, and audit trail in one expander.
  - Keeps source document, analysis details, file and processing details, extracted text, and downloads in expanders.
  - Requires comments before rejecting a document.
  - After approval or rejection, selects the next action item when one exists.
```

## Operating The VM

Connect with:

```bash
cd terraform
terraform output -raw ssh_command
```

Run the printed SSH command.

Useful remote commands:

```bash
sudo systemctl status oci-ai-document-review
sudo journalctl -u oci-ai-document-review -f
sudo systemctl restart oci-ai-document-review
sudo systemctl stop oci-ai-document-review
sudo systemctl start oci-ai-document-review
```

Remote paths:

```text
/opt/oci-ai-document-review
/opt/oci-ai-document-review/.env
/opt/oci-ai-document-review/data/metadata
/opt/oci-ai-document-review/data/reports
/opt/oci-ai-document-review/data/uploads
/opt/oci-ai-document-review/data/deleted
```

Expected runtime files on the VM:

```text
.env
data/metadata/*.json
data/reports/*.md
data/uploads/*
data/deleted/*.json
```

The default retention period is 30 days. The Streamlit app deletes expired local JSON metadata, Markdown reports, and preserved upload copies from the VM while protecting active in-flight records. Ansible installs `oci-ai-document-review-retention.timer` so the same local cleanup also runs daily on the VM. Terraform configures Object Storage lifecycle deletion for uploaded objects under `documents/` after the same number of days. The compliance knowledge base object under `compliance/` is outside that lifecycle rule. Deletion tombstones in `data/deleted` are deliberately retained outside the current cleanup; operate a separate tombstone-retention policy if audit policy requires expiry.

Unexpected runtime files on the VM:

```text
terraform/terraform.tfvars
terraform/*.tfvars
terraform/terraform.tfstate*
local laptop .env files
local private keys outside .oci/oci_api_key.pem
```

## Updating The App

After changing code locally:

```bash
.venv/bin/pytest
git status --short
git add <changed-files>
git commit -m "<message>"
git push origin main
./scripts/deploy.sh
```

The script reuses Terraform state, refreshes the app archive, reruns Ansible, updates dependencies if needed, and restarts the systemd service. The push and the VM deployment are intentionally both listed: GitHub records the release, while `./scripts/deploy.sh` applies it to `/opt/oci-ai-document-review` on the VM.

Verify the live VM after deployment:

```bash
ssh -i ~/.ssh/id_rsa opc@<vm-public-ip> "grep -n 'def dashboard_metrics_html' /opt/oci-ai-document-review/app.py && grep -n 'st.markdown(dashboard_metrics_html(metric_cards)' /opt/oci-ai-document-review/app.py && sudo systemctl is-active oci-ai-document-review"
curl -fsS -I http://<vm-public-ip>:8501
```

For the Dashboard `At a glance` cards specifically, the deployed `app.py` should contain `dashboard_metrics_html()`. That helper emits the metric cards as one compact HTML block, which prevents Streamlit Markdown from treating later card markup as an indented code block.

For the Upload selected-file preview, the deployed `app.py` should contain `selected_upload_files_html()`. That helper emits the selected-file list as compact HTML so Streamlit does not render raw upload preview markup as visible code text.

For Actions source downloads, the deployed `app.py` should contain `render_source_document_download()`. It reads the local working copy from `/opt/oci-ai-document-review/data/uploads` and exposes it through a `Download Doc for Review` button for the approver.

For OCI Generative AI content-safety failures, the deployed source should contain `src/safety_messages.py`. That helper replaces raw provider JSON such as `InvalidParameter` and `Inappropriate content detected` before it reaches UI display, metadata reloads, JSON downloads, or regenerated Markdown reports.

Runtime configuration is validated before the app starts. Invalid auth modes, negative or zero processing limits, out-of-range GenAI temperature, and unsafe compliance knowledge-base object names fail fast instead of starting a misconfigured service.

## End-To-End Verification

Use this checklist after any wiring or deployment change:

```text
1. .venv/bin/pytest
2. terraform validate
3. git commit and git push origin main, when the change should be recorded remotely.
4. ./scripts/deploy.sh
5. Confirm Terraform reports 0 unexpected infrastructure changes for code-only deploys.
6. Confirm Ansible finishes with failed=0 and restarts the service.
7. Confirm the deployed file under /opt/oci-ai-document-review contains the expected code.
8. Confirm service is active and enabled.
9. Hard refresh the browser or reopen the Streamlit URL.
10. Run OCI Preflight from Settings.
11. Upload a small real PDF or image.
12. Confirm the record reaches REVIEW_REQUIRED.
13. Confirm object_storage_path is populated.
14. Confirm analysis is populated.
15. Confirm the Markdown report exists.
16. Confirm Dashboard Review opens the selected single file or the best next actionable file from a compact multi-file group.
17. Confirm Actions shows the Decision panel near the top and the `Download Doc for Review` button when the local working copy exists.
18. Confirm approve or reject updates the review state.
19. Confirm Reviewed shows the closed record and that Approved/Rejected filters behave as expected.
```

Useful VM commands:

```bash
sudo systemctl is-active oci-ai-document-review
sudo systemctl is-enabled oci-ai-document-review
find /opt/oci-ai-document-review -path /opt/oci-ai-document-review/.venv -prune -o -type f \( -name "terraform.tfvars" -o -name "*.tfvars" -o -name "terraform.tfstate*" \) -print
```

## Network Model

```text
+------------------------------------------------------+
| VCN                                                  |
|                                                      |
|  Public subnet                 Private subnet        |
|  - Streamlit VM                - Future services     |
|  - Public IP enabled           - Public IP disabled  |
|  - Security list allows        - Security list allows|
|    22 and 8501 from CIDR         VCN CIDR traffic    |
|                                                      |
|  Public route table            Private route table   |
|  - 0.0.0.0/0 -> IGW            - OSN -> SGW          |
|                                - 0.0.0.0/0 -> NAT GW |
|                                                      |
|  Gateways                                            |
|  - Internet Gateway for public ingress               |
|  - NAT Gateway for private outbound internet         |
|  - Service Gateway for Oracle Services Network       |
+------------------------------------------------------+
```

No NSGs are created by this Terraform configuration.

## Security Notes

```text
Use a narrow allowed_ingress_cidr, usually your current public IP with /32.
Do not commit .env.
Do not commit terraform.tfvars.
Do not commit Terraform state.
Do not commit .deploy/.
Use your existing OCI policies and API keys from your laptop.
Rotate API keys according to your security process.
Review Object Storage retention and lifecycle rules before production use. The default deployment deletes uploaded document objects after 30 days.
Instance principals are the default VM authentication. Add OCI Vault for application secrets and identity-aware access before production.
```

## Cost And Changelog

The deployment can create billable usage, including Compute, Boot Volume, Object Storage, outbound networking, Document Understanding, and Generative AI usage.

See:

```text
docs/cost_estimate.md
CHANGELOG.md
```

The estimate is illustrative only. Request a formal quote from your Oracle representative before using it for budgeting or production planning.

## Troubleshooting

### Portal Does Not Open

Check:

```bash
cd terraform
terraform output -raw streamlit_url
terraform output -raw ssh_command
```

SSH to the VM and run:

```bash
sudo systemctl status oci-ai-document-review
sudo journalctl -u oci-ai-document-review -n 100
```

Also verify that your current public IP still matches `allowed_ingress_cidr` in local `terraform.tfvars`.

### Document Processing Fails

Check:

```text
OCI bucket exists.
OCI namespace is correct.
OCI policies allow the configured user to use Object Storage, Document Understanding, and Generative AI.
Selected GenAI region has active supported Cohere chat models.
Uploaded file is supported and below MAX_UPLOAD_MB.
Settings -> OCI Preflight passes.
Text-native files and PDFs with selectable text extract locally.
Images and image-only PDFs extract text with Document Understanding, with text-only OCR fallback if rich extraction fails.
Generative AI receives extracted content only after extraction succeeds.
Public-sector expense risk overlay runs after GenAI analysis and before metadata/report save.
```

### Recreate Infrastructure

Review carefully before destroying:

```bash
cd terraform
terraform plan -destroy
terraform destroy
```

This can remove cloud resources. Local ignored files such as `.env`, `.deploy/`, and Terraform state remain on your laptop unless you delete them.

## Manual publication verification

Automatic GitHub checks were removed at the maintainer's request. Before committing and pushing, stage only reviewed sources and safe examples, then run the index and source-package checks documented in [security notes](security_notes.md#publication-controls). A successful local check does not deploy the VM.

For the 2026-11-05 London apply/test/destroy evidence and optional-component limits, see [current acceptance evidence](e2e_acceptance_notes.md#2026-11-05-live-london-validation).

## Document-context budget

`MAX_DOCUMENT_CHARS` defaults to 50,000 and now bounds extracted text, OCR key/value fields and the table-count section together. Text has priority, and remaining space is used for fields and table count. The fixed `Text:` label and prompt instructions are outside this limit. Oversized fields can no longer bypass it, and unused fields are not rendered after the budget is exhausted. The processor records prompt version `2026-12-29.1` for traceability.

## Configuration and queue changes from the full review

- Run `./setup.sh --configure-only` to produce safely quoted private `.env` and tfvars files. Do not put newline/NUL characters or `${...}` interpolation markers in generated dotenv values.
- Applied Terraform outputs control the deployed cloud targets and intake prefixes. Edit tfvars deliberately, review the plan and use the deployment summary to confirm the resulting target.
- `.deploy/inventory.json` and `.deploy/ansible-vars.json` preserve operator values without shell/INI reparsing and remain local, private artifacts.
- A migration to instance-principal mode removes only the OCI config/key files previously managed by this playbook.
- Late duplicate tasks and intake replays cannot reopen reviewed/discarded cases. Use the explicit retry action for failed records. Intake staging is serialized independently from worker execution.
- Case questions must be 3–1200 characters after trimming. Evidence text uses the configured document-context budget; prompt instructions and evidence labels add overhead.
