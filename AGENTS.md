# Working in this repository

## Project structure

This project deploys, validates, and removes sample applications on Kubernetes
and OpenShift. The `k8sdeploy` command is a Python console script, installed from
this repository, which runs Ansible playbooks through `ansible-runner`.

- `k8sdeployer/cli.py`: command-line arguments and command handlers.
- `k8sdeployer/cluster.py`: cluster authentication and API access.
- `k8sdeployer/application_factory.py`: discovers applications from role directories.
- `k8sdeployer/apps/ansible_app.py`: runs playbooks and passes shared variables.
- `k8sdeployer/ansible/{deploy,validate,remove}.yml`: action entry points.
- `k8sdeployer/ansible/roles/<application>/`: application definitions.
- `scripts/windows/k8sdeploy-podman/`: Go launcher for running through Podman on Windows.

The Python package is at the repository root, not under `src/`. Applications form
a flat list. Each role directory becomes an application ID without registration.
Some roles require OpenShift, KubeVirt, a storage provisioner, or other cluster
extensions. Read the selected role's README, defaults, and tasks first.

## Local Python environment

Run these commands from the repository root. Python 3.12 is a useful baseline,
matching the container image. Install it and its venv support on the host first.

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
k8sdeploy --help
k8sdeploy list
```

Use `python3` instead if it selects a suitable installed Python version. The
editable installation makes local Python and role changes available immediately.
The `venv/` directory is already ignored by Git.

In each new shell, run `source venv/bin/activate`. For separate tool invocations
that do not preserve shell activation, use `venv/bin/python` and
`venv/bin/k8sdeploy` explicitly. `python -m k8sdeployer.cli` is another entry point.
Use `deactivate` to leave the environment.

Python dependencies include Ansible, ansible-runner, and Kubernetes clients.
The Kubernetes Ansible modules come from the `kubernetes.core` collection. If
Ansible reports that the collection is missing, install it with:

```bash
ansible-galaxy collection install kubernetes.core
```

For Python development tools, install `python -m pip install -e '.[dev]'`.

## Connect to a cluster

Use an existing kubeconfig and install `kubectl` for inspection. On OpenShift,
`oc` can also inspect resources. For an optional local Kubernetes cluster, install
kind and a supported container runtime, then run:

```bash
kind create cluster --name k8s-deployer-test
```

Select the same kubeconfig and context for the CLI and inspection commands:

```bash
export KUBECONFIG="$HOME/.kube/config"
export CONTEXT="kind-k8s-deployer-test"
kubectl --context "$CONTEXT" cluster-info
```

Replace `CONTEXT` with the intended existing context when using another cluster.
`--kubeconfig` and `--context` are supported global CLI options. Without an
explicit context, the kubeconfig's current context is used. Exporting
`KUBECONFIG` also makes the file available to Ansible modules.

Token authentication is available through `K8S_TOKEN` and `K8S_SERVER`, or through
the global `--token` and `--server` flags. Environment token/server values take
precedence over their corresponding flags. When both are set, token authentication
takes precedence over kubeconfig authentication.

## Deploy, validate, and remove applications

Global options such as `-v`, `--context`, and `--kubeconfig` must precede the
subcommand. Application options such as `-n` and `-e` follow it. Use an explicit
namespace in examples and verification runs. Without `-n`, it defaults to the
application ID.

Start with a pod that does not require persistent storage:

```bash
k8sdeploy list
k8sdeploy --context "$CONTEXT" deploy basic-pod -n deployer-basic-pod
k8sdeploy --context "$CONTEXT" validate basic-pod -n deployer-basic-pod
k8sdeploy --context "$CONTEXT" remove basic-pod -n deployer-basic-pod
```

For a database, check that the cluster has a suitable StorageClass. Parameter
names are defined by each role's `defaults/main.yml`, not by the CLI:

```bash
kubectl --context "$CONTEXT" get storageclass
k8sdeploy --context "$CONTEXT" deploy mysql -n deployer-mysql \
  -e '{"storage_size": "5Gi"}'
k8sdeploy --context "$CONTEXT" validate mysql -n deployer-mysql
k8sdeploy --context "$CONTEXT" remove mysql -n deployer-mysql
```

Pass the same relevant `-e` overrides to deploy, validate, and remove, especially
when overriding resource names or storage settings. `deploy -f` runs cleanup
before deploying. Its current cleanup call does not receive `-e` overrides, so
use a separate `remove` command when cleanup needs custom variables.

## Inspect application state

`validate` runs the selected role's checks and returns a nonzero status on
failure. Checks vary by role. MySQL validation checks pod readiness, queries
seeded data, and verifies a file checksum. A successful deploy alone does not
establish that application data is correct.

For example, inspect the MySQL namespace with:

```bash
kubectl --context "$CONTEXT" get pods,svc,pvc -n deployer-mysql
kubectl --context "$CONTEXT" get events -n deployer-mysql --sort-by=.metadata.creationTimestamp
kubectl --context "$CONTEXT" describe pods -n deployer-mysql
kubectl --context "$CONTEXT" logs -n deployer-mysql -l app=mysql --all-containers=true --tail=100
k8sdeploy -v --context "$CONTEXT" validate mysql -n deployer-mysql
```

Adjust namespaces, labels, and resource kinds to the selected role. Inspect PVCs
and StorageClasses for pending storage, and pod events/logs for image, scheduling,
or permission failures. Read `tasks/cleanup.yml` to determine what `remove`
deletes. Cleanup does not uniformly delete namespaces or cluster-scoped resources.

## Develop or extend an application

Use an existing role with similar resources as a reference. Add a new application
under `k8sdeployer/ansible/roles/<application>/` with this structure:

```text
defaults/main.yml
tasks/main.yml
tasks/deploy.yml
tasks/validate.yml
tasks/cleanup.yml
templates/             # If manifests need Jinja templating.
files/                 # If seed data or scripts are needed.
README.md              # Prerequisites, variables, and expected behavior.
```

- Dispatch from `tasks/main.yml` using `with_deploy`, `with_validate`, and
  `with_cleanup`, each guarded with `default(false) | bool`. The action playbooks
  set the corresponding flag.
- Put configurable values and false action defaults in `defaults/main.yml`.
  Shared runner variables are `namespace`, `server`, `token`, `verify_ssl`,
  `is_openshift`, `cluster_version`, and `use_role`. An explicit CLI context is
  also passed as the `context` extra variable.
- Prefer `kubernetes.core` modules for cluster operations. Follow nearby roles'
  authentication pattern and honor the selected namespace and context. Make
  OpenShift-specific resources conditional when the role supports both platforms.
- Make deployment repeatable and cleanup tolerate absent resources. Keep resource
  names consistent across deployment, validation, and cleanup.
- Validate the application's actual behavior or persisted data where relevant.
  Use bounded retries for asynchronous readiness and fail when checks do not pass.
- Document required operators, permissions, storage modes, and target-cluster
  prerequisites in the role's README. Migration-specific roles may include
  separate target prerequisites.
- For OpenShift migration fixtures, follow the
  [migration fixture README standard](docs/migration-fixture-readme.md).

## Verify changes

For CLI changes, run `k8sdeploy --help` and the affected subcommand's help. For a
new role, confirm it appears in `k8sdeploy list`.

For role changes, run deploy, validate, and remove against a suitable test cluster
with the same namespace and variable overrides. Check repeat deployment or cleanup
when changing their behavior. For migration scenarios, also validate after the
intended migration or restore. Report which cluster checks actually ran and any
checks blocked by missing cluster access or prerequisites.

The repository currently has no Python test suite. Do not report CLI discovery or
syntax checks as a substitute for cluster validation. If changing the Windows Go
launcher, run `go test ./...` in `scripts/windows/k8sdeploy-podman/`.

Keep changes consistent with nearby code and run `git diff --check` before
finishing. Write documentation and new files in English by default.
