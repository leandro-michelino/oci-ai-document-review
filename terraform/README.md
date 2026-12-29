# Terraform

This directory prepares the OCI resources for the MVP.

Contact: Leandro Michelino | ACE | leandro.michelino@oracle.com. In case of any question, get in touch.

Current project version: `v0.8.0`

Deployment is intended to run from your laptop only. There are no GitHub Actions or CI deployment workflows in this repository.

Do not commit:

- `terraform.tfvars`
- `terraform.tfstate`
- `.env`
- OCI config files
- API keys or private keys

Commit `terraform/.terraform.lock.hcl`. It pins provider checksums and keeps Terraform provider resolution consistent across machines.

Prepared resources:

- Private Object Storage bucket for uploads
- Object Storage lifecycle policy that deletes uploaded document objects under `documents/` after `retention_days`
- Same private Object Storage bucket also stores the curated compliance KB object at `compliance/public_sector_entities.csv`
- Optional Object Storage Events, OCI Functions, dynamic group, and policy for automatic intake from `incoming/`
- VCN with public and private subnets
- Security lists only, no NSGs
- Public route table to Internet Gateway
- Private route table to NAT Gateway and Service Gateway
- Internet Gateway, NAT Gateway, and Service Gateway
- Compute VM for the Streamlit app
- Exact-instance Dynamic Group and compartment/bucket-scoped runtime policy (instance principals enabled by default)
- Regional Object Storage lifecycle service policy restricted to the bucket, plus a propagation wait (enabled by default)
- Optional IAM policy for an existing admin group, disabled by default

Terraform does not deploy Streamlit application code. Application deployment is handled by `../scripts/deploy.sh` and `../ansible/playbook.yml` after Terraform creates or refreshes the infrastructure. Ansible writes `RETENTION_DAYS` to the VM and installs the daily local cleanup timer. When automatic processing is enabled, Ansible also installs `oci-ai-document-review-event-intake.timer` so the VM imports queue markers written by the Object Storage intake Function.

The portal can explicitly discard a failed document before the lifecycle period ends. That application action deletes only its `documents/<document-id>/...` source object; it does not target automatic-intake objects under `incoming/`. Terraform lifecycle deletion remains the broad retention backstop for all `documents/` objects.

The compliance knowledge-base CSV is not a Terraform resource. The app seeds it into the existing private bucket from `../data/compliance/public_sector_entities.csv` if `COMPLIANCE_ENTITIES_OBJECT_NAME` is missing at runtime. The lifecycle policy applies only to `documents/`, so the compliance KB under `compliance/` is not deleted by the document-retention rule.

Terraform 1.9 or newer is required. Root IAM permissions are needed for the lifecycle service policy; the home-region provider creates IAM resources. If an administrator has already configured that service grant, set `create_lifecycle_service_policy=false` or use setup `--existing-lifecycle-service-policy`. Runtime instance principals avoid copying your local OCI API key; setup `--vm-api-key-auth` explicitly opts into the legacy alternative.

`resource_prefix` isolates resource names for temporary validation. Buckets remain protected by `force_destroy=false`; inventory and deliberately empty the owned test bucket before destroying a validation environment.

Automatic processing is optional because OCI Functions requires an OCIR image and tenancy-scope IAM for the Function resource principal. Build and push `../functions/object_intake`, then set:

```hcl
tenancy_id                          = "ocid1.tenancy.oc1..exampletenancy"
enable_automatic_processing         = true
automatic_processing_function_image = "<region-key>.ocir.io/<namespace>/<repo>:<tag>"
event_intake_incoming_prefix        = "incoming/"
event_intake_queue_prefix           = "event-queue/"
```

Terraform validates that `tenancy_id` is a valid tenancy OCID, `automatic_processing_function_image` is populated when automatic processing is enabled, and event-intake prefixes are non-empty relative Object Storage prefixes that do not overlap each other or `documents/`. The Function dynamic group is scoped to the deployed `functions/object_intake` function, and its object policy is scoped to the configured project bucket. External systems then upload to `incoming/<expense-name-or-reference>/<file>`. The Function normalizes prefix slashes, writes queue markers to `event-queue/`, and the VM imports those markers through the normal processing workflow.

Create or choose a project compartment before deployment:

```text
ocid1.compartment.oc1..exampleproject
```

For an end-to-end deployment from the repository root, prefer:

```bash
./setup.sh
```

The root setup script validates local tools, creates or refreshes `.venv`, runs the setup wizard, runs local validation, applies Terraform, deploys with Ansible, waits for the Streamlit port, and prints the ready-to-use portal URL.

You can also run the setup wizard first. It validates the OCI profile, validates compartment OCIDs, fetches subscribed OCI regions, discovers the Object Storage namespace, separates runtime region from GenAI region selection, normalizes ingress CIDRs, asks for retention days, and probes OCI Generative AI before writing local config files.

Interactive setup:

```bash
python scripts/setup.py
```

Repeatable setup:

```bash
python scripts/setup.py \
  --compartment-id ocid1.compartment.oc1..exampleproject \
  --parent-compartment-id ocid1.compartment.oc1..exampleparent \
  --home-region your-home-region \
  --runtime-region your-runtime-region \
  --allowed-ingress-cidr 203.0.113.10/32 \
  --retention-days 30
```

Optional automatic intake can also be configured from setup after the Function image is available:

```bash
python scripts/setup.py \
  --compartment-id ocid1.compartment.oc1..exampleproject \
  --parent-compartment-id ocid1.compartment.oc1..exampleparent \
  --home-region your-home-region \
  --runtime-region your-runtime-region \
  --allowed-ingress-cidr 203.0.113.10/32 \
  --enable-automatic-processing \
  --automatic-processing-function-image <region-key>.ocir.io/<namespace>/<repo>:<tag>
```

Or copy the sample and edit it manually for recovery or advanced edits:

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Review the plan without applying:

```bash
cd terraform
terraform init
terraform plan
```

Show the structured platform output after deployment:

```bash
terraform output platform_summary
```

Apply only after explicit approval:

```bash
terraform apply
```

Expected network wiring:

```text
Public subnet
  - Streamlit VM
  - Public IP enabled
  - Route table sends 0.0.0.0/0 to Internet Gateway
  - Security list allows SSH and Streamlit from allowed_ingress_cidr
  - Open ingress such as 0.0.0.0/0 is rejected by variable validation

Private subnet
  - Optional Functions application when automatic intake is enabled
  - Public IP disabled
  - Route table sends Oracle Services Network to Service Gateway
  - Route table sends 0.0.0.0/0 to NAT Gateway
  - Security list allows VCN CIDR traffic
```

No NSGs are created by this configuration.

Terraform variable validation also checks VCN/subnet CIDR syntax and requires positive flexible-shape CPU and memory values before apply.

## Manual publication

Keep tenancy-specific inputs and state in ignored local files. The [publication checks](../docs/security_notes.md#publication-controls) scan the staged index and source archive before a push. Automatic GitHub workflows have been removed; local validation commands still apply.

The [London acceptance record](../docs/e2e_acceptance_notes.md#2026-11-05-live-london-validation) confirms a real apply/test/destroy of the default 17 resources and follow-up cleanup, including the boot volume and temporary IAM. All 23 resource declarations are represented in the [editable architecture](../docs/architecture_flows.md), including conditional resources not provisioned in that run.

## Runtime configuration from outputs

Ansible deployment reads the applied Terraform outputs for runtime region, compartment, bucket/namespace, GenAI region, retention and intake prefixes. The generated JSON inventory and variable files stay under ignored `.deploy/` with private permissions. This prevents a stale laptop `.env` from silently overriding infrastructure targets. Terraform declarations and resource counts are unchanged by this application/deployment review.

The IPv4 ingress check uses the parsed netmask. Canonical and noncanonical `/0` inputs are rejected, alongside invalid CIDRs and IPv6. Provider-free validation scenarios cover an allowed `/32` and these rejection cases; they do not provision or test network connectivity.
