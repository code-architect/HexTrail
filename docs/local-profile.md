# Local profile, workload fixture and support matrix — M01.07

This records the selected local evaluation design. `SELECTED` denotes a
design choice; `PROVISIONAL` denotes an experiment parameter; `OBSERVED`
denotes historical tool evidence. Runtime qualification and deployment
approval are recorded separately. No benchmark or production support promise
is implied by selecting a target.

Sources: [plan](../PLANS.md) sections 2, 4.5, 5 and 8;
[decision register](../DECISIONS.md); [requirements](../REQUIREMENTS.md);
[threat model](security/threat-model.md). Machine-readable specifications:
[local selection](../specs/fixtures/v1/local-profile.json) and
[performance fixture](../specs/fixtures/v1/local-performance.json).

## Selected track and components

The target is local development/evaluation: M00–M11, M12.01–M12.05 packaging
and offline validation, M14.01–M14.04 isolated rehearsal, and
M15.01–M15.04/M15.09–M15.10 local handoff. M13 and all live cloud/production
gates remain unselected, with the reason recorded as no approved live
deployment. Local V59–V64 rehearsals apply where the plan requires them;
they do not qualify an AWS site. The current task's execution results are
in PROGRESS.md.

| Selection | Intended behavior / first milestone | Qualification still required |
|---|---|---|
| Application image and Compose | Linux Python 3.12 image; isolated roles; API bound to 127.0.0.1:8080 / M02 | Build lock, probes, migration and isolated test runner; V02/V03/V06 |
| MySQL 8 family | Authoritative durable acceptance, work and grants / M02 | Exact supported patch/image and collation/transaction behavior; V06/V13/V16/V17 |
| Floci at internal `floci:4566` | Local AWS-compatible queue, object, config/secret and signal APIs / M02, expanded later | Pin image and probe each selected API; unsupported capability blocks its gate; V04/V05 and stage tests |
| Anvil, chain ID 31337 | Local development registry/proof destination / M02 node, M08 registry | Persisted network/deployment identity, history/restart and two canonical blocks including inclusion; V05/V32–V37 |
| Local identity | Synthetic scoped producer tokens and separate human sessions / M03 | Role grants, revocation, current authorization version and bootstrap; V07–V10 |
| Relay, workers and reconciler | Separate process roles over the same application core / M05 onward | Durable claims, generation/lease fencing and scoped replay; V18–V25 |
| Event and manifest archive | Independent jobs and exact-version object receipts / M07 | Conditional writes, keys, version/digest and hold/lifecycle behavior; V28–V31 |
| Local signer and anchoring | Development keys only, saved intent before send / M08 | Registry, nonce, signer authority and uncertainty/reorg handling; V32–V39 |
| Core observability | Planned `obs` profile: OTel Collector, Prometheus, Grafana, Jaeger / M11 | Redaction, alerting and load/fault evidence; V47/V48/V50. Extra log/mail/search tools stay deferred. |
| Isolated backup/restore and recovery rehearsal | Disposable local target / M11 then M14 | Verified data cut, later revocations and single writer; V51/V58–V62 as applicable |

Dependencies use a private Compose network. No host Docker socket is mounted
into the application/emulator. Acceptance needs the writer, required identity
configuration and writer authority. Queue/archive/RPC/telemetry calls stay
outside that transaction; their outage must not fabricate success for a stage
or roll back accepted data. Worker readiness reflects only its stage's required
dependencies. Required authorization/configuration failures fail closed. Metrics
export failure is reported through surviving diagnostics without becoming an
acceptance dependency. Stage-specific policies are in ARCHITECTURE.md.
When `obs` is implemented, Grafana/Jaeger host access is also loopback-only
(127.0.0.1:3000 and 127.0.0.1:16686); collector/metrics endpoints stay internal.

The selected profile is synthetic-only, loopback-only for the public API,
development-chain-only, with no real notification recipients or automatic
retention deletion. Deployed TLS is still required for deployed profiles;
deferring local TLS does not waive that requirement.

## Optional profiles — all deferred and off

These are selection records, not implemented configuration flags. Each entry
in the selection JSON has `selected: false` and `runtime_flag: null`. Before
activation, document its concrete setting, role-specific readiness/failure
policy, cost, independent CI job and removal/migration path, then run its entry
tests. The case IDs in the manifest are starting references; activation also
requires the full applicable PLANS.md section 8 contracts. An enabled security
dependency must fail closed when required.

| Profile ID / plan profile | Revisit after | Reason for deferral |
|---|---|---|
| `alternate_aws_emulator` / alternate emulator | M02 | Floci is selected; a replacement needs the same capability tests. |
| `local_tls` / Nginx and local TLS | M02 | Loopback synthetic evaluation does not need a host trust-root installation. |
| `oidc` / Keycloak or other IdP | M03 | Local identity is selected; real federation/MFA belongs to D03 approval. |
| `redis` / cache or limits | M04 | SQL is authoritative; add a cache only after evidence warrants it. |
| `kafka` / Kafka or Redpanda | M05 | HTTP is the selected producer interface. |
| `policy_enrichment` / policy enrichment | M06 | No additional rule set/provider is selected; preserve producer bytes. |
| `async_export` / large asynchronous export | M10 | Synchronous bounded CSV is the selected contract. |
| `websocket_status` / WebSocket status | M10 | Bounded polling is the selected status interface. |
| `extra_log_search_mail` / Loki, Alloy, Mailpit or OpenSearch | M11 | Core observability is already selected; extra sinks are not required. |
| `local_kubernetes` / Kubernetes rehearsal | M12 | Compose is the reference local environment. |
| `alternate_chain_archive` / alternate proof or archive backend | M12 | Anvil/Floci S3 are selected; alternate adapters need migration and parity evidence. |

## Provisional runtime limits

The selection JSON copies PLANS.md 4.5: 256 KiB body, depth 16, identifiers
1–128 characters; search 50/default and 200/max, 31-day window and 15-minute
cursor; synchronous CSV at most 5000 rows/10 MiB; scheme 1/partition 0;
seal at 100 events or 30 seconds; lease 30 seconds/renewal 10 seconds/queue
visibility 60 seconds; up to eight failed attempts per generation with full
jitter capped at 300 seconds; sweeper every five seconds in pages of 100;
local chain 31337 with two canonical blocks including inclusion.

These are local parameters, not observed capacity, latency, retention duration
or deployment service targets. The schemas enforce structural limits; request,
query, cursor, lease and destination behavior still needs runtime tests. D04's
canonicalization and proof v1 remain frozen; this profile changes no evidence
format, tenant boundary or authorization behavior.

## Local performance fixture — specified, not run

`local-performance.json` is the V48 starting workload, seed 20261221. It is
input to the future M11 workload runner, not a generated database or a new
M01 runner. M11 must record the generator algorithm/version so that a fixed
seed and workload definition can be reproduced across trials.

| Fixture element | Provisional value / required interpretation |
|---|---|
| Isolation | Unique Compose project, generated protected test credentials, synthetic installation `inst-performance`; no real data or endpoints. |
| Data | Start with tenant-perf-a and 10,000 events. Add tenant-perf-b/c for 30,000 total preloaded events: two apps per tenant and 5000 events per app. Same external IDs across scopes exercise isolation. |
| Body sizes | 80% 1024-byte, 15% 16,384-byte and 5% 261,120-byte complete UTF-8 JSON bodies. Count actual serialized bytes, excluding headers; generate valid string filler rather than truncating fields. |
| Operation mix | 70% new submissions, 10% identical accepted retries, 15% scoped reads and 5% evidence checks. Use explicit read/export/verify grants, never a producer credential for reads. |
| Tenant/app mix | Normal tenant shares 34/33/33%; noisy-tenant trial 70/15/15%; apps share 50/50 within each tenant. These shares are independent of the operation mix. |
| Correctness and baseline | One client first; two-minute warm-up at 1 request/s, five-minute baseline at 5 requests/s. Baseline one tenant before the three-tenant workload. |
| Ramp and stability | Five minutes each at offered rates 10/25/50/100 requests/s, then three five-minute stable trials at a measured sustainable rate. Reject a rate with unrecovered backlog, unsafe resources or unreconciled receipts. |
| Burst and soak | One-minute burst at up to twice the sustainable rate within the 100 request/s cap; 30-minute local soak at the selected rate. An interrupted soak is incomplete. |
| Concurrent CSV | One bounded, authorized/audited export at a time during the mixed workload; compare its projection and scope. |
| Destination faults | Deny archive, proof RPC, then both for 60 seconds each in isolated proxy/adapter paths. Allow at most 600 seconds to observe drain per case; record remaining work/hold on timeout. Do not accidentally disable the entire shared emulator. |
| Safety | At most 100 offered requests/s, 64 in flight, 250,000 accepted unique events including preload, 20 GiB run growth and two-hour run duration. Require at least 10 GiB free on both host and container data storage. Stop on data mismatch, deadline, insufficient space or unsafe pressure; report partial results honestly. |

Record revision, seed, machine CPU/architecture/count/RAM/storage, current
host/container free disk, Docker CPU/RAM/disk allocation, versions, DB settings,
worker/pool counts, load-generator placement, mining settings and actual rates
before comparison. The local confirmation policy needs the extra canonical
block; ensure local fixture mining/drain permits it and record the cadence.
The M00 hardware/tool snapshot below is not a substitute for run metadata.

Report offered and completed throughput separately, per operation and tenant;
p50/p95/p99 for HTTP acceptance/search/export and commit-to-archive/seal/verified
evidence; backlog count/age/growth/drain; tenant fairness; CPU/RAM/disk,
connections, lock waits, deadlocks and dependency error rates. Reconcile every
accepted unique scoped key against receipts, archive versions, sealed membership
and registry commitments after drain. Explain each duplicate, rejection, hold
and unresolved effect. Any unexplained data mismatch fails correctness
irrespective of latency.

Throughput, latency, availability, RPO and RTO fields remain null. Actual results
and variance must precede budget proposals and stakeholder approval (D07).
Safety caps can stop a trial before the requested soak ends; that trial does
not satisfy the complete V48 gate. No workload ran during M01.07.

## Support and qualification matrix

This matrix describes project targets and evidence, not current vendor support
lifecycle or security status. Verify exact versions, upstream support, licenses
and compatibility when locking M02 and again for releases/upgrades. A version
family or local CLI presence alone does not establish supported operation.

| Surface | Selected or observed value | Evidence / unverified work |
|---|---|---|
| Application runtime | SELECTED Python 3.12 in Linux containers | Exact image/digest and package lock pending M02; no application runtime is qualified yet. |
| Web/core adapters | SELECTED Flask 3, Gunicorn, Click/Jinja, Pydantic at inbound boundaries; SQLAlchemy 2/PyMySQL/Alembic | Exact compatible patches/licenses and import/wiring tests pending M02 and first use. |
| Local database | SELECTED MySQL 8 family | Exact currently supported patch/image pending M02; migrations, collation, concurrency and restart evidence required. |
| Local AWS adapter | SELECTED boto3/botocore → Floci | Exact SDK/emulator images and selected SQS/S3/config/secret/signal capabilities pending probes. No assertion of production parity. |
| Local proof adapter | SELECTED Web3.py and Foundry/Anvil | Exact releases/images pending qualification; registry, network fingerprint, block/receipt history and restart checks still required. |
| Core observability | SELECTED OTel, Prometheus, Grafana, Jaeger | Exact patches/images and restricted/redacted configuration pending M11. |
| Test/build tools | SELECTED pytest/coverage, Ruff/mypy, Forge, Playwright, Locust, Toxiproxy and planned CI scanners | Add and lock at first behavior; actual suites/CI and scanner results remain pending. |
| Specification calculation tools | OBSERVED Python 3.13.15, Node v24.20.0; rfc8785 0.1.4 pinned | M01.05 verified only frozen vectors/contracts on those tools. This is not Python 3.12 app runtime qualification or a full dev-dependency lock. |
| Windows host | OBSERVED Windows 11 Home Single Language x64, 23.7 GiB visible RAM and 461.3 GiB free C: at M00 | Historical inventory, not minimum hardware or a current free-space check. Native Windows app deployment is not qualified. |
| Container tooling | OBSERVED M00 Git 2.56.1, Docker client 29.9.3, Compose 5.7.1, default WSL2 Docker distribution | Docker daemon was unreachable at M00. Refresh before M02; no container/server/platform compatibility pass is recorded. WSL1 support is not required by this target. |
| Other host OS/CPU architectures | No observed qualification | Linux/macOS host and ARM64 runs require separate build/service/browser evidence; do not infer from Linux container selection. |
| AWS/customer production, alternate chain/archive/IdP | Not selected for this local candidate | D03/D05/D06/D08 and applicable M12–M15 live qualification/authorization required. |
| Upgrade/support lifetime | No customer support window assigned | D02 compatibility/upgrade evidence and D09 named owner/window before customer release. |

## Readiness of remaining decisions

SCOPE-01 resolves the plan's D01 scope label; the older package-naming D01 is
preserved historically. D10 resolves the source mapping to AGENTS.md before
M02 scaffolding: `audit_system/domain`, `audit_system/application` including
ports, with framework-specific code confined to adapters/bootstrap. No source
was moved and the HTTP/event/proof contracts remain unchanged.

The decision register assigns real onboarding, privacy/retention, external
chain funding, deployed providers, regional authority/recovery, budgets and
release rights/ownership to their later gates. None is required to use
synthetic data, local keys, loopback services or perform M01.08's offline
walkthrough. M02 still needs a functioning engine, pins/locks and capability
probes; those are local implementation prerequisites, not inferred passes.
M01.08 remains required before the M01 gate can close.
