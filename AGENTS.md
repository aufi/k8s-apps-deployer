# Working with test applications

- Verify role changes with `deploy`, `validate`, and `remove` on a suitable test
  cluster. Use an explicit context, a dedicated namespace, and the same relevant
  overrides for all three actions. If cleanup needs overrides, run `remove`
  explicitly: `deploy -f` does not pass them to cleanup.
- When changing deployment or cleanup behavior, also test a second deployment
  or removal. Report which cluster checks ran and what blocked any others.
  CLI discovery and syntax checks do not establish that the workload runs.
- A migration fixture may deliberately fail on unmodified OpenShift. Preserve
  the source condition it tests. Follow the [migration fixture README standard](docs/migration-fixture-readme.md)
  for target prerequisites, expected Crane behavior, and evidence from the run.
- Write documentation and new files in English unless requested otherwise.
