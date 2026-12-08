# README standard for migration test applications

Use this format for roles that test migration from Kubernetes to OpenShift,
including `xks2ocp-*` and provider-specific fixtures such as `aks-store-demo`.
Keep the README in the role directory. It should let someone reproduce the case,
decide what belongs in migration documentation or in Crane, and verify the
migrated application without a walkthrough from the role author.

Use the headings below in order. Keep requirements, expected results, and
observed results distinct. For an inapplicable step, say why, for example
`Not applicable: no persistent data to transfer`. For an untested step, state
what is missing and how to run the check.

## Required sections

### Migration scenario

Start with the application ID, supported source platform, intended OpenShift
target, and the behavior under test. Describe the few resources and relationships
that matter to the migration, such as a StatefulSet and its PVC, an init container
and its ServiceAccount, or a private load balancer and its Service. State what
must survive and what can be recreated. Link to the manifests or role templates
that make the case reproducible.

### Prerequisites

Separate source and target requirements. List relevant cluster versions or
capabilities, permissions, network access, image access, storage class and
access mode, and any required operators. Give the names and defaults of
role variables needed for this scenario or link to `defaults/main.yml` in the
role. List credential inputs by name without including their values.

For target-only setup, name the person or role responsible, provide the manifest
or exact procedure, and state when to run it. For an SCC (Security Context
Constraints) prerequisite, identify which ServiceAccount needs it and why the
restricted policy is insufficient. Document what a non-admin migration user can
do and what an OpenShift administrator must do separately.

### Deploy and validate on the source

Provide copyable commands with an explicit source context, namespace, and role
ID. Use `k8sdeploy --context "$SOURCE_CONTEXT" deploy` and `validate`, with `-n`
and the applicable `-e` overrides after the subcommand. Record the expected
source result and how to capture a baseline for comparison after migration.

For stateful fixtures, give a command to create a source-only sample record or
file and record its value or checksum. Choose a marker that the target image
or seed script cannot regenerate, and that `validate` does not write on its own.
Run the source check before exporting manifests or transferring data.

### Export and migrate with Crane

- Pin the `k8sdeploy` revision, Crane release or commit, and the transform plugins
  and configuration used by this scenario. Give the commands in execution
  order and identify their input and output directories. Check flags against
  the pinned version. In the current Crane CLI, `crane apply` renders manifests
  to disk; applying them to OpenShift is a separate `oc` or `kubectl` operation.
- Capture the authored or rendered source manifests, the actual Crane export,
  and the expected final manifest changes. Link to sanitized fixtures or
  artifacts where available. Keep relevant source-only objects and fields in
  the export evidence even when the target output must exclude them. Remove
  secrets and identifying values before sharing; keep selectors, references,
  and relevant annotations consistent when replacing values.
- For PVC-backed data, show how data is copied or restored and in what order
  relative to creating the target PVC and starting its consumers. Name the
  transfer tool and version, source and target claims or mapping, StorageClass
  mapping, and any required quiescing. Manifest export and rendering alone do
  not transfer volume contents.
- Call out manual edits or workarounds and include the minimal diff. If the
  current Crane build cannot produce the expected output, give the reproducible
  failing step and link the issue once filed. Report a manual target experiment
  separately from migration with unedited Crane output.

### Expected OpenShift changes

Give a small table with columns **Object and field**, **Source value or
behavior**, **Expected target**, and **Owner and reason**. Use object kind,
name or name pattern, and the field path. Identify the specific container
for a PodTemplate field, including whether it is an init container, regular
container, or sidecar. Include fields and behavior that must be preserved.

Assign each change to Crane, the platform administrator, or the operator
following migration documentation. For an automatic transformation, say what
input identifies the case and what Crane should do if it cannot safely proceed.
If behavior depends on the environment, such as selecting a private OpenShift
router, identify the required input or manual decision. For an intentionally
blocked scenario, state the expected diagnostic, where it should appear, and
the prerequisite that allows migration to continue.

### Validate on OpenShift

Give the commands and expected results using an explicit target context and
namespace. Test the migrated resources without redeploying or reseeding the
fixture on the target. Use `k8sdeploy validate` only if it supports the migrated
target. Otherwise provide a standalone equivalent.

Separate API compatibility checks, actual Pod admission and readiness, and
application behavior. If SCC is relevant, inspect the SCC and effective
identity of the admitted pods. For persisted data, read the source-only marker
before any target-side write, then verify that a new write can be read back.
For networking, say where each check runs and what it proves: a request from a
pod does not establish reachability from an external client. Include a negative
check when the scenario depends on rejection or on remaining private.

### Cleanup

Give source and target cleanup steps. State which namespace, PVCs, storage,
load balancer resources, or cluster-scoped objects remain and who may delete
them. Keep evidence until the run is recorded. Remove only test resources and
any prerequisites created exclusively for this test.

### Verification status

Use a table with columns **Stage**, **Status**, and **Evidence or blocker**.
Record the date, source Kubernetes/provider, target OpenShift version, Crane
revision and plugins, and storage or network settings relevant to the result.
Report source, export, transform/render, target admission, data transfer,
runtime validation, and cleanup separately, as applicable. Use `Passed`,
`Failed`, `Not run`, or `Not applicable`. Link sanitized evidence such as
commands, logs, input/output manifests, diffs, and validation results. A
successful source deploy or an API compatibility check is not proof of a
successful OpenShift migration.

## Copyable outline

```markdown
# <Application name>

## Migration scenario
## Prerequisites
## Deploy and validate on the source
## Export and migrate with Crane
## Expected OpenShift changes
## Validate on OpenShift
## Cleanup
## Verification status
```

## What existing fixtures illustrate

| Fixture | What to capture in this format |
| --- | --- |
| [AKS Store Demo](../k8sdeployer/ansible/roles/aks-store-demo/README.md) | Replace the internal Azure `LoadBalancer` with a `ClusterIP` Service, remove the provider annotation, and document private routing as a separate decision. Check the in-cluster path and intended private client path separately. The demo has no PVC. |
| [Orders PostgreSQL](../k8sdeployer/ansible/roles/xks2ocp-orders-postgresql/README.md) | Record the source `fsGroup: 0`, expected target SCC assignment, and proof that a source-only record survived PVC migration. The seeded row digest alone can also match a fresh install. |
| [Fixed-identity PostgreSQL](../k8sdeployer/ansible/roles/xks2ocp-fixed-identity-postgresql/README.md) | Enumerate pod and container identity fields separately and record which safeguards stay. Removing those fields by hand tests target behavior but does not verify a Crane transform. |
| [Root init volume ownership](../k8sdeployer/ansible/roles/xks2ocp-root-init-volume-ownership/README.md) | Preserve the root init container's security context. Report the administrator-managed SCC for the named ServiceAccount and check admission both with and without that prerequisite. |
| [Payments API with init and sidecar](../k8sdeployer/ansible/roles/xks2ocp-payments-api-with-init-and-sidecar/README.md) | Remove the source database's `fsGroup: 0`, preserve restrictive settings on the workload and each container, and verify init completion, sidecar and API readiness, and retained payment data. A direct OpenShift deploy does not exercise the transform. |
| [Multi-resource app](../k8sdeployer/ansible/roles/multi-resource-app/README.md) | Capture resource references and a functional HTTP check. The existing usage examples use an older command form; take Crane flags and pipeline order from the version under test. |
