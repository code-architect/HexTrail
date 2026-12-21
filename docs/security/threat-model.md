# Threat model — M01.06

Status: design review for the local evaluation track, 21 December 2026.
This models the existing requirements, D03–D06/D08 decisions and architecture.
Controls below are specified controls, not evidence of runtime enforcement.
Threat IDs are stable references for later test and release evidence. A listed
V-case is a required future check unless PROGRESS.md records its actual result.

## Assets, actors and trust assumptions

Protect tenant/app isolation; accepted event bytes and immutable receipts;
ordered membership, manifests and proof history; archive versions and keys;
grants, sessions and credentials; durable jobs, attempts and replay history;
exclusive writer/signing authority; and trustworthy installation artifacts.
Payload confidentiality, evidence availability and honest status reporting
matter independently of integrity checking.

An attacker may be an unauthenticated caller, an authorized producer submitting
false assertions, a user with a stolen/revoked credential, a tenant administrator
exceeding their scope, a compromised runtime process, or a privileged operator
of one dependency. Faults include lost responses, duplicate/out-of-order delivery,
stale views, provider outages, disk exhaustion and recovery from an older cut.
The model also considers coordinated control and states where detection is
unavailable rather than assuming a trusted administrator is always honest.

| Boundary | Who can assert or control data; read/modify/delete capability | Required authority and separation |
|---|---|---|
| Producer → HTTP/use case | Producer controls envelope, actor/resource assertions and request rate; can submit/withhold observations. Credentials permit only their current tenant/app ingestion and retries. | Resolve scope from current grants; producer assertions never authenticate an actor. No producer search/export/admin access. |
| Browser → session/UI/export | Browser user controls URL, forms, filters, cursor and displayed strings; a stolen session exposes its current grants. User can copy any legitimately released bytes. | Current membership, field permissions, CSRF, escaped output and bounded audited export. A UI restriction alone is insufficient. |
| Operator → control plane/runtime | Operator with installation/host privileges can replace configuration, processes, volumes or keys; platform/tenant admins have narrower application roles. | Separate installation operation, tenant lifecycle, tenant administration, customer data, migration, recovery and signing privileges. |
| Relay/queue → worker | Queue operator can read references, inject/replace/reorder/delete messages or acknowledgements; compromised worker can issue effects within its credentials. | Queue is an untrusted dispatch hint. Load tenant/subject from durable job, validate stage/generation and authorize the service identity. |
| Use case → database | Restricted app roles perform scoped operations; database administrator can read/alter/delete rows or restore older data and lie about projections. | Composite scope constraints, append-only accepted facts, atomic commit units, least privilege and independent evidence comparison. |
| Archive adapter → object service | Archive administrator may read stored objects with decrypt rights, alter mutable copies, remove versions or deny reads; worker has only its stage permissions. | Exact destination/version/digest, conditional creation, scoped server reads, separate credentials and protected recovery copies. |
| Anchor worker → signer/registry | Signer operator controls signing availability and authorized key use; compromised signer can authorize unwanted commitments with that key. | Validate saved intent, network/registry and authority; reserve nonce, persist signed result before send; API cannot sign. |
| Observer → external RPC | RPC endpoint can give stale, missing, inconsistent or false network/receipt/block/mapping data, observe requests, or deny service. | Pin deployment/network identity, inspect canonical observations against policy and compare independent observations where required. |
| Primary → recovery site | Recovery operator can restore an old cut, lose messages, restore revoked grants, or bring up a competing writer/signer. | Independently enforced fencing, reconciled data and entitlements, explicit authority transfer and separate signing enablement. |
| Repository/dependencies/CI → release | Contributor, package/image supplier or compromised CI can replace code, fixtures, lockfiles or artifacts and expose build credentials. | Reviewed trusted revision, pinned dependencies/images, isolated CI secrets, scans and immutable release evidence. |

The local host owner controls MySQL, Floci, Anvil and development keys. Local
anchoring is a functional rehearsal; it supplies no independent protection
against that host controlling all copies. Deployed independence, provider
qualification, keys and recovery authority remain explicit D06/D08 choices.

## What changes before and after anchoring

| Property | Accepted, before independent anchoring | After independently checked anchoring |
|---|---|---|
| Tenant and payload privacy | Current authorization, scoped storage access, safe output, restricted logs and encryption controls apply. | Same controls apply. A root grants no read rights and hides no payload already exposed elsewhere. |
| Event and membership integrity | Stored canonical bytes, digest, ordered links, sealed manifest and independently retained copies permit comparisons. A privileged actor controlling all unanchored copies can rewrite them consistently. | Compare provided bytes, scoped range and manifest with the trusted root and successful canonical registry receipt under the selected policy. A discrepancy must produce mismatch/hold, not fabricated verification. |
| Truth and completeness | The system can bind an authenticated submission to accepted bytes; producer actor, action and time remain assertions. | Inclusion still establishes neither truth nor activities omitted before ingestion. Receipt/producer reconciliation can expose a missing acknowledged event, not an unreported action. |
| Availability and deletion | Durable intents, backups, independent archive and recovery records are needed. Missing/held/expired evidence must be visible. | A root does not restore payloads, decryption keys or manifests. Unavailable content precludes full-content verification. |
| Ordering and freshness | Sequence is committed per partition; accepted time and producer time have separate meanings. Status must identify pending work. | Inclusion, continuity, receipt observation, canonicality and verification freshness remain separate assertions. Reorganizations supersede observations without erasing history. |
| Independent detection | Receipt, archive and telemetry comparisons require at least one trusted surviving source. | A locally stored "verified" flag is insufficient; obtain the expected deployment and canonical commitment through the qualified trust boundary. Coordinated compromise of all sources may remain undetectable. |

## Threat register and verification ownership

Severity describes the consequence if the scenario succeeds, not a measured
likelihood. Each entry identifies detection or explicitly states its limit.
Test owners are implementation roles; named deployment/release owners are still
required by D09. Checks must use synthetic data and disposable destinations.

### Producer boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM01 / Critical | Producer for A forges tenant/app, reuses B's event ID or guesses a reference to read/write B's data or infer its existence. | Authorize before lookup, bind trusted tenant/app everywhere, deny producer reads, use scoped constraints and 404 for inaccessible objects. Test A/B with identical app/event names and compare responses and stored rows. Anchoring does not remedy an access leak. | Identity/API/storage owners; V08, V09, V15. Denials plus no foreign rows, counts, payload or artifact disclosure. |
| TM02 / High | Authorized producer lies about actor, action, occurrence time or omits an action, while submitting otherwise valid bytes. | Bind authenticated producer separately and preserve assertions exactly. A proof verifies recorded bytes, not real-world truth. Producer-side source reconciliation is required to discover omissions; without an independent source, false semantics or pre-submission omission cannot be detected by this platform. | Product/producer integration owner; V12, V13, V27, V39. Provenance and verification descriptions must expose this limit; these checks do not prove producer truth. |
| TM03 / Critical | Caller exploits ambiguous JSON/time/number interpretation or races conflicting retries to store different accepted representations or orphan work. | Strict decode and bounded input, frozen v1 canonicalization, unique case-sensitive scoped key, atomic receipt/sequence/two intents, writer resolution for uncertain commit. Compare received keys with exactly one committed representation and immutable receipt. | API/persistence owner; V11–V17. Spec vectors already checked in M01.05; live rollback/concurrency and input-boundary cases remain pending. |

### Browser and export boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM04 / Critical | User tampers with URLs/cursors, retains an expired/revoked session or switches tenant to read another scope or an ungranted payload. | Recheck current membership, app and field grants per operation; bind cursors to scope/filter/order and expiry; secure session lifecycle and no-store responses. Attempt missing/wrong scope and stale grants in UI/API/CLI, not only fixture evaluation. Copies already downloaded cannot be revoked. | Identity/discovery owner; V08, V09, V40, V44, V45. No data/metadata leakage and blocked stale sessions. |
| TM05 / High | Stored producer strings execute in a page or spreadsheet; a forged browser mutation uses the user's authority. | Escape output, enforce CSRF for mutations including login/logout, restrict sessions, and encode CSV formula-leading values using the documented representation. Render synthetic hostile strings and compare exported cells in supported clients; verify missing CSRF is denied. | UI/export owner; V42, V44, V45. Escaped HTML, denied mutation and client-specific CSV results. Anchoring changes neither risk. |
| TM06 / Critical | User extracts unbounded or unaudited exports, or receives bytes after authorization/audit-start fails. | Separate export/payload grants; bound queries, rows and encoded bytes; authorize and commit export start before release; record terminal/interrupted outcomes. Interrupt/revoke/fail audit writes and reconcile start/outcome records with released bytes. | Export/storage owner; V41–V43. No unaudited stream or partial excess response; canary values absent outside allowed output. |

### Operator and control boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM07 / Critical | Tenant/platform admin grants themselves content or runtime authority, bypasses suspension or changes policy without an audit record. | Role ceilings and delegation rules, explicit current grants, expected-version changes and same-transaction control audit; separate installation/tenant/data roles. Attempt self-escalation, race suspension with acceptance and fail the audit insert. Host-level bypass is TM09/TM24 rather than prevented by API roles. | Identity/admin owner; V07–V10. Denied escalation, invalidated sessions and no unaudited successful mutation. |
| TM08 / Critical | Operator or compromised app leaks payloads, tokens, signed bytes or keys via logs, traces, metrics, backups, configuration, debug endpoints or public service bindings. | Restricted service privileges/network, secret references, safe error/telemetry fields, protected files/backups and production-settings guards; no raw payload/credentials on-chain. Insert synthetic canaries and inspect all sinks, exceptions and build logs. Scan bindings and artifact contents. No later proof can undo disclosure. | Platform/security owner; V30, V33, V46, V47, V49, V53–V55 as selected. Canary absence and denied secret/data access; actual deployed controls need qualification. |

### Database boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM09 / Critical | Database administrator changes/deletes an event, receipt, chain, membership or status; serving code presents a fabricated VERIFIED flag. | Application append-only rules and scoped least privilege restrict ordinary roles. Recompute evidence and compare independent archived versions, retained producer receipts and trusted external commitments. Before anchoring, consistent rewriting of all copies may be undetectable; after anchoring, independent comparison exposes disagreement but does not restore bytes. | Persistence/verification/recovery owners; V13–V17, V26, V27, V30, V39, V51, V62. Report mismatch, gaps or unavailable bytes and isolate affected work. |
| TM10 / Critical | Compromised/stale process or a crash commits incomplete acceptance, skips a sequence or overwrites a newer worker result after lease expiry. | One acceptance unit, fixed lock order, unique scoped links, head locks, expected version/fencing token and durable result/next intent before queue delete. External effects require idempotency plus reconciliation; a SQL lease alone cannot undo them. Inject failures and stale results and reconcile receipts, links and destinations. | Persistence/delivery owner; V16–V20, V24, V25, V29, V33, V50. No false 202, sequence reuse or duplicate logical completion; preserve evidence on ambiguity. |

### Queue and worker boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM11 / Critical | Queue operator or delivery injects foreign-scope/cross-stage pointers; worker trusts message tenant, payload or stale generation. | Queue contains references only. Verify runtime identity/stage, load subject/scope from DB, validate generation and claim; never inherit a producer's expired identity. Reject malformed/foreign pointers with safe failure diagnostics. Suspension preserves authorized committed work; security holds block affected effects. | Delivery/security owner; V08, V09, V19, V21. No foreign data lookup/effect; held work stays held. |
| TM12 / High | Queue drops, duplicates or delays messages/acks, or relay/scheduler outage strands accepted work and hides backlog. | Durable outbox/job ledger, short claims, bounded retry, sent-but-unfinished scans and independent archive capacity. Queue loss is reconstructed from eligible durable rows; terminal and held work is not blindly reopened. Monitor oldest pending age, attempts and parked work; exercise concurrent recovery. | Delivery/operations owner; V18–V24, V38, V47, V50. Reconciled accepted receipts and visible overdue/parked stages. |
| TM13 / Critical | Operator performs cross-tenant, reasonless, stale or concurrent replay; completed effects run again or history is erased. | Separate replay permission, subject scope, expected version, actor/reason/audit and preserved logical identity. Reconcile destination before retry; DONE cannot replay and PARKED opens only a new execution generation. Compare replay ledger and actual archive/anchor receipts after concurrent requests. | Recovery/delivery owner; V19, V21, V22, V29, V35. One authorized new generation and no second logical side effect. |

### Archive boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM14 / Critical | Object provider/operator substitutes bytes or versions, reuses a prefix across tenants, loses PUT response or makes a conflicting object look successful. | Freeze destination/key/version and digest, conditional create, scoped server retrieval with decrypt rights and digest verification, separately persisted event/manifest receipts. Read back exact version and reconcile ambiguous writes. Independent root comparison detects modified evidence after anchoring; never return mismatched content as valid. | Archive/verification owner; V04, V28–V30, V38. Same logical object on retry; conflict quarantined and unauthorized prefix denied. |
| TM15 / Critical | Object admin, retention worker or failed restore deletes evidence/keys or bypasses a hold; API reconstructs expired data or falsely claims complete verification. | No automatic purge locally; explicit versioned lifecycle, hold checks, retained commitment/tombstone, key/destination references and independent backup. Exercise hold/deletion race and missing version/key; compare accepted receipts and archive inventory. Anchoring cannot prevent deletion or decrypt without keys. Missing independent copies leave permanent evidence loss, which must be reported. | Archive/policy/recovery owner; V30, V31, V39, V51, V58, V62. Held data retained; expired/unavailable outcomes explicit; original retries do not recreate erased payloads. |

### Signer and registry boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM16 / Critical | Compromised anchor worker/key operator signs wrong network/registry/root, reserves competing nonces or broadcasts before durable intent. | Separate signer rights from API, validate immutable intent/authority/deployment, persist nonce reservation and encrypted signed result before send; registry rejects unauthorized/conflicting commitments. Compare saved intent, attempt/hash and registry observation; test disabled/unauthorized signer and crash points. A fully compromised authorized key can create unwanted commitments; mismatch detection needs independent manifest/deployment evidence. | Signer/registry owner; V32–V36, V56. No pre-save broadcast or new unrelated nonce after ambiguity; disagreement holds submissions. |
| TM17 / High | Signer/RPC outage prevents archive or forces blind re-sign/re-send, while raw signed bytes escape in diagnostics. | Independent archive jobs/resources, bounded stage I/O, protected signed storage, same saved attempt reconciliation and safe telemetry. Pause signing independently; keep unknown delivery visible. Compare original transaction hash/registry before another decision and check canaries. | Anchoring/archive owner; V28, V33, V35, V38, V47. Archive advances despite RPC outage; pending proof remains honest and secrets absent. |

### External RPC and status boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM18 / Critical | RPC lies about chain identity, contract/code, receipt success, mapping, block or confirmations; stale cache is shown as current verification. | Qualify network/deployment identity beyond chain ID; inspect correct contract/event/mapping and canonical block under policy; compare independent observations and record source/time/components. Provider disagreement remains INDETERMINATE/HELD rather than VERIFIED. If every qualified observation source is controlled, this comparison cannot independently detect the lie. | Chain-observer/verification owner; V34, V36, V37, V39, V56. Wrong deployment, inconsistent observations and stale results rejected or labeled. |
| TM19 / Critical | Canonical history changes or local node is reset under the same chain ID; superseded evidence remains VERIFIED and new submissions use the wrong deployment. | Recheck canonicality and deployment identity, keep append-only observations, supersede reports and reconcile original intent; halt unsafe submissions until reviewed. Exercise snapshots, altered blocks, replaced code and unavailable receipts. No unconditional finality promise. | Chain-observer/operations owner; V35–V39. Reorg/unknown/stale status propagated consistently to API/UI/CLI, with historical checked time retained. |

### Recovery site and authority boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM20 / Critical | Recovery operator promotes a stale site while old DB writer/signer/broadcast path remains usable; DNS hides concurrent mutation. | Independent authority and enforced fencing of every mutation path, including direct endpoints and stale credentials. Acknowledgement from old writer or DNS change is insufficient. Stop if fencing is unproven; signing has its own resume gate. Probe both sites under partition/lease loss and retain authority/epoch evidence. | Recovery/authority owner; V59–V61. At most one holder; no mutation/broadcast by old authority. Local rehearsal does not qualify live DR. |
| TM21 / Critical | Restored DB loses an acknowledged event or complete batch, resurrects revoked grants, reuses sequence/nonce, or recreates expired evidence. | Reconcile receipts, accepted keys, jobs, replicas, archive versions/keys, registry and current entitlements before writes; quarantine gaps/divergence and rebuild queues from durable rows. Preserve producer input for scoped replay where available. A root alone cannot recover missing bytes or missing revocations; require independent recovery sources or remain closed. | Recovery/identity owner; V31, V51, V58, V60–V62. Separate recovered/missing/divergent counts, enforced later revocations, no fabricated continuity or zero-loss claim. |

### Build and release boundary

| ID / severity | Harmful outcome and actor capability | Specified prevention and detection | Verification owner / planned evidence |
|---|---|---|---|
| TM22 / Critical | Contributor/dependency/CI compromise changes authorization or evidence rules, swaps artifacts or alters both expected fixtures and checker to manufacture a pass. | Review format/security changes against accepted decisions and trusted revision; pin/lock packages and images, enforce import boundaries, scan dependencies/images/secrets and retain artifact/checksum provenance from a trusted release record. Independently replay frozen vectors and clean builds. Two calculators in one compromised checkout are not independent release authorities. | Build/security/release owner; V02, V26, V49, V52–V54, V63–V65. Reviewed revision/artifact identity, reproducible build evidence and no silent scanner failure. |
| TM23 / Critical | Upgrade/rollback reinterprets historical bytes, drops work, rolls back revocations, leaks CI secrets or admits incompatible old worker messages. | Keep old format readers and permission rules; versioned schemas/migrations, explicit compatibility gates, restricted CI secrets and isolated test data. Exercise populated upgrade, old messages/fixtures, interrupted migration and controlled rollback; compare original receipts/grants/queue ledger. | Migration/release owner; V06, V09, V21, V47, V49, V52, V64. Compatible rollback preserves accepted evidence and security state; unsafe candidate remains blocked. |
| TM24 / Critical | One host/operator controls primary, all archives/backups, signer, development chain, recovery authority and monitoring, and replaces every account of history. | Separate deployed authority/copies/keys and retain independently trusted receipt and commitment sources when that assurance is required. The local single-host track cannot provide that separation. If all trusted sources are replaced consistently there may be no available independent detection; do not present a local test as proof against this actor. | Adopter/security/release owners; D06/D08/D09, V51, V55–V65 as selected. Review actual authority relationships and retained evidence; this review cannot qualify coordinated compromise away. |

## Availability, privacy and remaining decisions

Resource exhaustion spans TM03, TM06, TM12 and TM17: bound input/query/export
work, worker concurrency, pools, retries and scan pages; preserve archive
capacity during proof failure. Observe backlog age, throughput, fairness, disk,
pool/lock pressure and destination errors. V38, V46, V48 and V50 must demonstrate
backpressure and recoverable work without false acceptance. D07 budgets remain
unmeasured; an offline fixture provides no capacity or availability guarantee.

On-chain data is limited to the architecture's opaque proof commitment. Raw
events, tenant labels and credentials must not enter proof calls, logs or queue
envelopes. Protected signed transaction bytes leave protected storage only
through the authorized broadcast adapter; exclude them from telemetry, errors
and queues. Commitment timing, transaction activity and permitted query metadata
can still be visible to providers. D05/D06 must resolve
acceptable disclosure before real customer data or an external chain is used;
anchoring does not remove that exposure. V32, V46 and V47 inspect emitted
content and telemetry, while V55/V56 qualify selected deployed providers.

Recovery fencing must disable old installation mutation/signing/broadcast
paths and reconcile outstanding saved or sent intents before enabling a new
signer. It does not cancel a transaction already submitted to the network;
the recovery record must account for that transaction and its nonce/outcome.

| Open item / owner role | Existing decision and required disposition |
|---|---|
| Producer truth and pre-submission omissions / producer integration | TM02 is a product assurance limit. Record available upstream evidence; do not infer it from a root. |
| Unanchored rewrite and coordinated control / adopter security | TM09/TM24 need a surviving independent source. D06/D08 select actual trust boundaries; the local profile has no host-independent guarantee. |
| Sensitive-field policy, retention and holds / tenant policy + security | D05 remains unresolved for real data/destructive lifecycle. Keep local automatic purge disabled and validate the chosen policy before enabling those operations. |
| Human identity, MFA/federation and real onboarding / identity owner | D03 requires the actual identity choice and revocation tests before real onboarding. Optional IdP controls apply only if selected. |
| Deployed signer, chain, providers and metadata / signer + adopter | D06 requires approved deployment/network, permissions, finality policy and provider trust before external funded transactions. Development signing stays local. |
| Independent recovery authority, key/identity recovery and accepted data cut / recovery owner | D08 must resolve enforceable fencing, current entitlements, backup/key access, approved sites and recovery gaps before live failover. Fail closed if authority or state cannot be established. |
| Measured limits, support matrix and selected profiles / platform owner | D02/D07 and M01.07 define tested versions and fixture profile. M11 provides local load/fault evidence; selected live environments need their own evidence. |
| Named owners, contact and artifact distribution / release owner | D01/D09 and M15 require actual release ownership, license/distribution choice and a trusted handoff. Role labels here are not named deployment approval. |

M01.07 resolved the decision labels: the plan's D01 maps to SCOPE-01 in
DECISIONS.md; the earlier package/module D01 remains historical, with active
source placement in D10. Publication and license remain open in REQUIREMENTS.md
section 8. The crosswalk supplies neither publication nor distribution approval.

## Review and evidence procedure

M01.06 completion means the ten requested boundaries and their harmful outcomes
have been reviewed against the architecture, permission/lifecycle fixtures and
V-case definitions. It does not close the runtime security or release gates.
Keep sanitized results under `artifacts/<run-id>/<milestone>/`; retain protected
evidence separately. Reports must identify the revision, profile, threat IDs,
commands, actual pass/fail/skipped results, test owner and unresolved cases.

At the implementing milestone, register each referenced V-case with concrete
test names in the runner/coverage map introduced by M02. A fixture check of
synthetic trusted facts cannot close a real tenant-isolation, expired-lease,
provider or recovery test. When detection depends on a trusted source that is
absent, report the evidence unavailable; do not convert that case into a pass.

Revisit this model when an identity provider, destination, signer, network,
permission, telemetry sink, retention action, deployment profile or recovery
authority changes. A change to tenant isolation, event format or proof behavior
still requires the existing project decision process before implementation.

Source contracts: [requirements](../../REQUIREMENTS.md),
[architecture](../../ARCHITECTURE.md), [plan](../../PLANS.md),
[decisions](../../DECISIONS.md), [role/lifecycle interpretation](../../specs/README.md),
[canonicalization v1](../../specs/canonicalization-v1.md) and
[proof v1](../../specs/proof-v1.md).
