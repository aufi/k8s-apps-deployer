# README standard for migration test applications

Use these eight `##` headings, in order, for Kubernetes-to-OpenShift fixtures.
Link to role manifests and scripts for implementation details. Document the
decisions a migration guide or a Crane regression test would need.

## Migration scenario

Name the source platform and the condition the fixture deliberately exercises.
State what must survive migration and what may be recreated. If the unmodified
workload should fail on OpenShift, describe where and why.

## Prerequisites

Separate source requirements from target setup. For each target prerequisite,
say who provides it, when, and how the migration user can check it. For a custom
SCC, identify the ServiceAccount that needs it and why restricted admission
cannot meet the workload's requirements.

## Deploy and validate on the source

Give the commands and overrides that reproduce this case in a dedicated
namespace. Record a baseline before export. For persistent data, create a
source-only record or file that neither deployment nor validation can regenerate.

## Export and migrate with Crane

Give the commands in order for the pinned Crane revision and plugins. Link the
sanitized source manifest, actual export, and rendered output or diff. Preserve
relevant provider fields and references when redacting. Separate rendering from
applying to the target. For PVCs, specify claim and StorageClass mappings, the
transfer method, and when to stop and start writers. Show any manual workaround
as a diff against Crane output so it can become a reproducible tool issue.

## Expected OpenShift changes

| Object and field | Source value or behavior | Expected target | Owner and reason |
| --- | --- | --- | --- |

Include fields Crane must preserve as well as those it should change. Identify
the container when a rule depends on its role. Specify how Crane can recognize
the case, when it should report a prerequisite, and which decisions belong to
the migration operator or platform administrator instead.

## Validate on OpenShift

Test the migrated workload without redeploying or reseeding it. Give the command
and expected result for actual pod admission and application behavior. Read the
source-only marker before testing a new write. For a private endpoint, identify
where the client runs; for an expected rejection, capture the diagnostic before
applying the prerequisite.

## Cleanup

Give the source and target cleanup steps. Identify resources retained or shared
outside the fixture, including provider resources and administrator-owned grants.

## Verification status

| Stage | Status | Evidence or blocker |
| --- | --- | --- |

Record the run date, role revision, cluster versions and relevant configuration.
Report source validation, export, transformation, data transfer, target admission,
runtime checks and cleanup separately. Use `Passed`, `Failed`, `Not run`, or
`Not applicable`, with sanitized evidence or a reason. A manual fix can verify
the proposed target configuration; it does not establish that Crane produced it.
