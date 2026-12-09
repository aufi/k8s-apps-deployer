# AKS Store Demo

This role adapts the [Microsoft all-in-one manifest](https://github.com/Azure-Samples/aks-store-demo/blob/ee37ec8ce8600159450d0dc6010f74efa340c6fd/aks-store-all-in-one.yaml) under the [MIT license](LICENSE.upstream). It runs the storefront, admin UI, order, product and makeline services, RabbitMQ, and DocumentDB. The application images are version 2.2.0, RabbitMQ is 4.3.2, and DocumentDB is `pg17-0.112.0`. Image digests are in `vars/main.yml`.

This is an AKS source workload for migration tests. The `store-front` Service always uses `type: LoadBalancer` and `service.beta.kubernetes.io/azure-load-balancer-internal: "true"`. Deployment requires an assigned load balancer IP, and validation checks HTTP access through that IP from inside the cluster. All other services stay `ClusterIP`. There are no PVCs. The test verifies that orders reach the database while the application is running; orders are not expected to survive migration. The role does not use the upstream traffic generators or require managed Azure databases, an ingress add-on, or an Azure identity for the application.

## Deploy and validate on AKS

Use a dedicated namespace on an AKS cluster with Linux nodes and access to GHCR, Docker Hub, and `registry.access.redhat.com` for the Python validation image. The AKS load balancer integration must be able to provision an internal frontend on the cluster network. The caller needs access to the Kubernetes API, permission to manage this role's resources and validation Jobs, and permission to read Pods and their logs. Use `non_admin_user: true` with an existing namespace if the caller cannot create namespaces.

```bash
export KUBECONFIG="$HOME/.kube/config"
CONTEXT=your-aks-context
NAMESPACE=deployer-aks-store-demo
export AKS_STORE_RABBITMQ_PASSWORD="$(openssl rand -hex 24)"
export AKS_STORE_DOCUMENTDB_PASSWORD="$(openssl rand -hex 24)"

k8sdeploy --context "$CONTEXT" deploy aks-store-demo -n "$NAMESPACE"
k8sdeploy --context "$CONTEXT" validate aks-store-demo -n "$NAMESPACE"
```

Keep the same passwords in the environment for repeat deployments. To change them, remove the demo and deploy again. RabbitMQ and DocumentDB use credentials from a Kubernetes Secret. The DocumentDB connection accepts the local demo server's self-signed certificate.

Validation runs a temporary Job that fetches the catalog through the assigned load balancer IP without a proxy. A second Job sends one synthetic order through the in-cluster storefront and waits for the makeline API to return its ID and matching items from DocumentDB. The product service seeds the catalog on startup.

To also check reachability from the Ansible runner, run validation from a host that can route to the private frontend:

```bash
k8sdeploy --context "$CONTEXT" validate aks-store-demo -n "$NAMESPACE" \
  -e '{"aks_store_validate_from_runner": true}'
```

For the exposure check, record the internal frontend and subnet from Azure and verify that the storefront is unreachable from a test client without private network access. Record the AKS version, network profile, node OS and architecture, and the results of the client checks with the run.

If the load balancer IP stays pending, inspect the `store-front` Service events with `kubectl --context "$CONTEXT" -n "$NAMESPACE" describe svc store-front`.

## Export for transformation tests

After successful AKS validation, retain the authored configuration and a namespace export from the pinned Crane version used for the run. Sanitize the export before sharing it, including `Secret.data`, credentials in annotations, subscription and network identifiers, IPs, hostnames, and UIDs. Keep the Azure internal load balancer annotation, ports, selectors, and consistent references. Keep controller-generated objects such as any `CiliumEndpoint` in export evidence; they are not part of the deployable target configuration.

## Expected OpenShift behavior

Transform the exported manifests to use a `ClusterIP` for `store-front` and remove the Azure annotation. If clients need access, add a Route on a verified private router. Recheck access from the intended private network and confirm no public frontend exists. Leave `store-admin`, RabbitMQ, and DocumentDB unexposed. Inspect actual Pod admission and test that the upstream images can start under the target SCC, including nginx writable paths and the DocumentDB startup process.

After applying the transformed manifests and confirming that the pods are ready, run the application check directly. This check uses the in-cluster Services. Check HTTP access through the target private endpoint separately.

```bash
kubectl --context "$TARGET_CONTEXT" -n "$TARGET_NAMESPACE" run aks-store-order-check \
  --image=registry.access.redhat.com/ubi9/python-311@sha256:a0bdb55576fc5b8d6704279307817828ef027e1065533ceba133fe9516003a6c \
  --restart=Never --rm -i --command -- python -c \
  "$(<k8sdeployer/ansible/roles/aks-store-demo/files/validate-order.py)"
```

## Remove

```bash
k8sdeploy --context "$CONTEXT" remove aks-store-demo -n "$NAMESPACE"
```

Removal deletes the named application resources and leaves the namespace. After an AKS run, also confirm that the internal Azure LB frontend and rules created for `store-front` are gone. Leaving shared AKS load balancer infrastructure in place is expected.

## Verification status

Deploy, validate, and remove passed on AKS v1.34.12. The Jobs read the catalog through the internal load balancer and verified order readback from DocumentDB. The optional runner check timed out from a host that could reach the Kubernetes API but not the internal frontend.

Order readback also passed on kind with Kubernetes v1.35.0. With the storefront stopped, the Job reported a connection failure. Ansible removed the Job in both cases. AKS export and OpenShift runtime checks are pending.
