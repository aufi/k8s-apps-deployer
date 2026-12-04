# xKS-to-OCP network-isolated orders

This non-admin fixture combines a PostgreSQL StatefulSet/PVC, a non-root
Python orders API, standard Kubernetes Ingress, and default-deny NetworkPolicies.
The policies permit only ingress-controller-to-API traffic, API-to-database
traffic, and DNS egress. It is portable Kubernetes source content; use a CNI
that enforces NetworkPolicy (Minikube with Calico is supported).

Validation confirms the policies, persistent deterministic orders through the
API, and an API-mediated post-migration write/read. The application namespace must exist when
`non_admin_user=true`.
