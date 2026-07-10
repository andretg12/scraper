# Facebook Group Vehicle Intelligence — Engineering Work Log

This document is the canonical execution plan and handoff record for turning this
repository into a reliable, authorized Facebook Group vehicle-listing collection
and price-comparison tool.

It is intentionally detailed so a new engineer or autonomous agent can select one
ready task, understand its context and constraints, implement it, prove its
acceptance criteria, and leave a useful handoff without relying on conversation
history.

## 1. Program status

Last reviewed: 2026-07-10

Program state: **Canonical hardened baseline consolidated; foundational product
tasks ready**

Current repository facts at review time:

- `main` contains the original public Facebook Page scraper.
- `cursor/p0-scraper-refactor-2833` / draft PR #1 is the canonical implementation
  baseline. Merge commit `574b23f` combines the modular P0 refactor, session and
  diagnostic hardening, review fixes, and this execution plan.
- `cursor/live-scrape-hardening-2833` / draft PR #2 is explicitly superseded by
  PR #1 and must not receive new work.
- The canonical PR does not yet have CI status checks; this is QLT-001.
- The implemented product scrapes public Page engagement. It does not yet scrape
  member-only Groups, extract vehicle listings, persist history, or compare
  prices.
- Dependency integrity, Python source compilation, and all six existing tests
  pass on the canonical baseline.

Before starting any task, verify these facts; branches and PRs may have changed.

## 2. Product objective

Build an internal tool that uses one legitimate Facebook session to collect posts
from an explicit allowlist of Groups that account is already authorized to view,
extract exotic-vehicle listing data, retain price history, and provide a
comparison dashboard.

The target end-to-end path is:

```text
Authorized session
  -> allowlisted Group
  -> incremental post collection
  -> full source post parsing
  -> vehicle-listing classification and extraction
  -> normalization and deduplication
  -> durable price history
  -> comparison and review dashboard
```

## 3. Non-goals and mandatory guardrails

The program optimizes for low request volume, security, recoverability, and
transparent failures. It does not promise that browser automation can never be
detected or that an account can never be restricted.

The following are out of scope:

- Account farming, token farming, or account rotation.
- Proxy rotation intended to evade platform controls.
- CAPTCHA, checkpoint, 2FA, or access-control bypass.
- Automated Group discovery or joining.
- Scraping Groups the configured account cannot legitimately view.
- Collection of member profile histories or unrelated personal metadata.
- Triggering a Facebook scrape directly from a dashboard page load or refresh.
- Infinite retries after an authentication, checkpoint, or access-denied signal.
- Committing credentials, cookies, session storage, private post fixtures, or
  raw member data.

Every implementation must:

- Stop and require human re-authentication when Facebook presents a challenge.
- Apply explicit per-account and per-Group collection budgets.
- Minimize retained source data and document retention.
- Keep source links so extracted claims remain auditable.
- Use official Meta APIs wherever the required access is legitimately available.

## 4. Target architecture

```mermaid
flowchart LR
    S[Scheduler] --> P[Collection policy]
    P --> W[Authenticated Group worker]
    V[Encrypted session vault] --> W
    T[Group allowlist] --> W
    W --> C[Checkpoint and access detector]
    C -->|Allowed| R[Raw Group post parser]
    C -->|Challenge| H[Stop and human re-auth]
    R --> E[Vehicle listing extractor]
    E --> N[Normalizer and deduplicator]
    N --> D[(PostgreSQL)]
    D --> A[Comparison service]
    A --> U[Authenticated dashboard]
    R --> Q[Parser quarantine]
    E --> Q
    O[Logs metrics alerts] --- S
    O --- W
    O --- E
```

Expected code boundaries:

```text
src/
  acquisition/
    session.py
    group_loader.py
    access_detector.py
    collection_policy.py
  parsing/
    selectors.py
    group_post_parser.py
  listings/
    classifier.py
    extractor.py
    normalizer.py
  persistence/
    models.py
    repository.py
    migrations/
  services/
    sync_service.py
    comparison_service.py
  jobs/
    worker.py
  observability/
    logging.py
    metrics.py
web_app.py
tests/
  fixtures/
  unit/
  integration/
```

This layout is a target, not a mandate. Changes are acceptable when recorded in
the decision log with rationale.

## 5. Core domain contracts

The detailed schema is finalized in `DOM-001`, but implementations should preserve
these concepts.

### GroupPost

Required fields:

- Stable internal ID.
- Facebook Group ID and configured display name.
- Source post ID and canonical permalink.
- Full visible post text.
- Visible publication timestamp and collection timestamp.
- Author display name only when required for listing provenance.
- Visible image/video references and attachment metadata.
- Reaction, comment, and share counts when available.
- Source content hash, parser version, and collection run ID.

### VehicleListing

Required fields:

- Source post relationship.
- Listing classification and confidence.
- Year, make, model, and trim.
- Asking price and source currency.
- Normalized comparison price and normalization timestamp/rate source.
- Mileage and unit.
- Location.
- VIN only when explicitly present in the listing.
- First-seen, last-seen, and inactive/sold state.
- Per-field extraction confidence and human-review state.

## 6. Definitions of ready and done

### Definition of Ready

A task is ready when:

- All dependencies listed on the task are complete.
- Required product decisions are recorded.
- Test fixtures contain no unauthorized private data.
- The engineer can describe the input, output, and failure behavior.
- No unresolved blocker changes the public contract.

### Definition of Done

A task is done only when:

- Every acceptance criterion is checked.
- Tests cover success, expected failure, and at least one boundary case.
- Existing tests still pass.
- Logs and errors do not expose secrets or private post content.
- Configuration and operational behavior are documented.
- Database changes include forward and rollback guidance.
- The implementation is committed, pushed, and represented by a PR.
- The task entry and work-session log include evidence, commands, files, commit,
  PR, decisions, and remaining risks.

## 7. How to pick up work

1. Read Sections 1–6 and the task's context, dependencies, and instructions.
2. Confirm the task is marked `READY` and no other owner is active.
3. Add your owner/run identifier, branch, and UTC start time to the task.
4. Change its status to `IN PROGRESS` in the same commit as the first meaningful
   change, or in a dedicated claim commit.
5. Run the documented baseline validation before changing behavior.
6. Implement only that task unless a dependency must be repaired.
7. Record scope changes in the decision log before broadening the task.
8. Run the task validation and capture concise evidence.
9. Update the task to `DONE` or `BLOCKED`, then add a work-session entry.
10. Leave the branch and working tree clean.

Do not place secrets or real private Group content in this document.

Status values:

| Status | Meaning |
|---|---|
| `BACKLOG` | Defined but dependency-blocked or not prioritized |
| `READY` | Dependency-complete and available to claim |
| `IN PROGRESS` | Claimed by one owner |
| `BLOCKED` | Cannot proceed; blocker is documented |
| `REVIEW` | Implementation complete and awaiting review |
| `DONE` | Acceptance criteria and handoff complete |
| `CANCELLED` | Intentionally removed with rationale |

## 8. Dependency map and delivery sequence

```text
PLAN-001 (done)
  -> BASE-001
      -> QLT-001
      -> ARC-001
      -> SEC-001
          -> AUTH-001 -> AUTH-002
      -> DOM-001 -> DB-001 -> DB-002
      -> TGT-001

AUTH-002 + TGT-001 + DOM-001
  -> ACQ-001 -> ACQ-002 -> ACQ-003
  -> POL-001

ACQ-003
  -> PARSE-001 -> PARSE-002
  -> PARSE-003 (decision-gated)

PARSE-002 + DOM-001
  -> LST-001 -> LST-002 -> LST-003 -> LST-004
  -> LST-005 (optional fallback)

DB-002 + ACQ-003 + PARSE-002
  -> SYNC-001 -> JOB-001

LST-004 + DB-002
  -> CMP-001 -> API-001 -> UI-001 -> UI-002

QLT-001 + JOB-001
  -> OBS-001 -> REL-001 -> DEP-001 -> E2E-001
```

MVP boundary: `BASE-001` through `CMP-001`, plus the minimum parts of
`OBS-001` needed to operate safely. LLM fallback, full comment threads, and
production deployment are not required to prove the vertical slice.

## 9. Task backlog

### PLAN-001 — Establish architecture and canonical work log

Status: `DONE`

Priority: P0

Dependencies: None

Context:

The repository lacked a durable product plan and was still oriented toward public
Page engagement metrics.

Instructions:

1. Record repository and PR baseline.
2. Define product objective, constraints, architecture, domain contracts, tasks,
   acceptance criteria, risks, decisions, and handoff procedure.
3. Link this document from the README.

Acceptance criteria:

- [x] A single root work-log document is discoverable from the README.
- [x] Every planned task has context, instructions, dependencies, and measurable
  acceptance criteria.
- [x] Security and platform-control boundaries are explicit.
- [x] New engineers have a claim, validation, and handoff protocol.

Evidence:

- Files: `WORKLOG.md`, `README.md`.
- Validation: documentation link check and `git diff --check`.

---

### BASE-001 — Consolidate the canonical baseline

Status: `DONE`

Priority: P0

Dependencies: PLAN-001

Owner / branch / started: Cursor agent /
`cursor/p0-scraper-refactor-2833` / 2026-07-10 20:40 UTC

Completed: 2026-07-10

Context:

Draft PR #1 contains the modular refactor. Draft PR #2 contains that refactor plus
session and scrape-diagnostic hardening. Continuing on both branches creates
duplicate review and ambiguous ownership.

Instructions:

1. Compare PR #2 with PR #1 and `main`.
2. Treat PR #2 as the likely canonical branch because it includes PR #1's commit;
   verify rather than assume.
3. Resolve review findings and ensure session files remain gitignored.
4. With repository-owner approval, mark the redundant PR as superseded.
5. Update Section 1 with the resulting canonical branch and commit.

Acceptance criteria:

- [x] One documented canonical implementation branch contains all intended
  baseline work.
- [x] There is no conflicting duplicate implementation PR.
- [x] The canonical branch has a clean working tree and no committed secrets.
- [x] Python source compilation and the existing test suite pass.
- [x] README and this work log describe the actual merged or pending baseline.

Validation:

```bash
git status --short --branch
git log --oneline --decorate -10
python3 -m compileall -q src web_app.py tests
python3 -m pytest -q
```

Handoff evidence required: canonical branch, commit, PR URL, superseded PR
disposition, commands and results.

Result:

- Canonical branch: `cursor/p0-scraper-refactor-2833`.
- Canonical merge commit: `574b23f`.
- Canonical PR: <https://github.com/andretg12/scraper/pull/1>.
- PR #2 is marked superseded and points contributors to PR #1.
- `config/facebook_storage.json` is gitignored; only a placeholder example is
  committed.
- `pip check`, source compilation, and all six tests pass.

---

### QLT-001 — Establish reproducible tooling and CI

Status: `READY`

Priority: P0

Dependencies: BASE-001

Owner / branch / started: Unassigned

Context:

Dependencies use open-ended lower bounds, there is no lockfile, and the canonical
PR has no automated checks.

Instructions:

1. Define supported Python version(s) in `pyproject.toml`.
2. Configure pytest, Ruff, and type checking for the maintained modules.
3. Produce a reproducible dependency lock using the selected project tool.
4. Add CI for install, compile, lint, tests, and dependency auditing.
5. Cache Playwright binaries where supported; do not run live Facebook tests in
   normal CI.
6. Move test-only packages out of runtime dependencies.

Acceptance criteria:

- [ ] A clean environment can install from the documented lock deterministically.
- [ ] CI runs on every PR and required checks are visible.
- [ ] CI performs compile, lint, unit/integration-fixture tests, and dependency
  audit.
- [ ] No CI job requires Facebook credentials or live Facebook access.
- [ ] Local developer commands exactly match CI commands.

Validation:

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
```

Handoff evidence required: workflow URL, tool versions, lock update procedure,
and any temporarily excluded lint/type rules.

---

### ARC-001 — Record service boundaries and architecture decisions

Status: `READY`

Priority: P0

Dependencies: BASE-001

Owner / branch / started: Unassigned

Context:

The existing `FacebookScraper` combines orchestration and DataFrame conversion.
The target system needs explicit acquisition, parsing, extraction, persistence,
jobs, and query boundaries.

Instructions:

1. Create ADRs for process boundaries, sync versus async execution, database,
   browser lifecycle, and dashboard access.
2. Define Python interfaces for loader, parser, extractor, repository, sync
   service, and comparison service.
3. Specify which exceptions cross each boundary.
4. Keep the existing Page scraper working until its retirement is separately
   approved.

Acceptance criteria:

- [ ] ADRs explain selected options and rejected alternatives.
- [ ] Interface contracts include inputs, outputs, idempotency, and failure modes.
- [ ] Group functionality does not overload `scrape_page_posts()`.
- [ ] No UI module directly controls Playwright in the target design.
- [ ] The architecture diagram and target package layout remain accurate.

Validation: architecture review by one engineer who did not author the ADRs.

---

### SEC-001 — Threat model, authorization, privacy, and retention policy

Status: `READY`

Priority: P0

Dependencies: BASE-001

Owner / branch / started: Unassigned

Context:

Authenticated Group posts can contain personal information. A leaked Playwright
storage state can grant account access. Platform restrictions and data-retention
requirements must be addressed before collecting real Group data.

Instructions:

1. Map assets, trust boundaries, actors, abuse cases, and data flows.
2. Define authorized account and Group ownership/approval process.
3. Classify session files, raw posts, media, derived listings, and logs.
4. Define encryption, access, retention, deletion, audit, and incident procedures.
5. Document platform/terms review and obtain the appropriate organizational
   approval before production collection.
6. Decide whether author display name, comments, VIN, and media are necessary.

Acceptance criteria:

- [ ] Threat model covers credential theft, session reuse, unauthorized targets,
  SSRF, data leakage, excessive collection, and dashboard abuse.
- [ ] Every data category has owner, purpose, access role, and retention period.
- [ ] Challenge/CAPTCHA behavior is explicitly “stop and alert.”
- [ ] Secrets and private fixtures are forbidden from Git and application logs.
- [ ] Product owner records decisions for comments, media, authors, and VIN.

Validation: security/privacy review sign-off recorded in the decision log.

---

### DOM-001 — Define GroupPost and VehicleListing schemas

Status: `BACKLOG`

Priority: P0

Dependencies: ARC-001, SEC-001

Owner / branch / started: Unassigned

Context:

The current `Post` model contains only date, engagement, text, ID, and URL.
Price comparison requires separate source-post and extracted-listing contracts.

Instructions:

1. Implement typed `GroupPost`, `MediaReference`, `VehicleListing`,
   `FieldConfidence`, and `ScrapeRun` models.
2. Distinguish source values from normalized values.
3. Represent unknown values as optional fields, never invented defaults.
4. Use timezone-aware timestamps and decimal monetary values.
5. Version parser and extractor output.
6. Preserve the existing Page `Post` model for compatibility.

Acceptance criteria:

- [ ] Models serialize and deserialize without precision or timezone loss.
- [ ] Currency values use `Decimal`; mileage contains explicit unit.
- [ ] Every listing links to exactly one source post and source permalink.
- [ ] Unknown values remain `None`, not `0` or empty fabricated values.
- [ ] Schema version and per-field confidence are represented.
- [ ] Unit tests cover complete, partial, and invalid model construction.

Validation:

```bash
python3 -m pytest -q tests/unit/test_domain_models.py
```

---

### DB-001 — Add database schema, migrations, and repository contracts

Status: `BACKLOG`

Priority: P0

Dependencies: DOM-001, ARC-001

Owner / branch / started: Unassigned

Context:

CSV-only output cannot support incremental sync, deduplication, price history, or
auditable comparisons.

Instructions:

1. Select PostgreSQL for production; allow SQLite only as a documented local
   development adapter if repository behavior remains equivalent.
2. Add migrations for Groups, scrape runs, source posts, media references,
   listings, price history, and extraction failures.
3. Implement repository interfaces with transactional writes.
4. Keep raw HTML outside the relational database unless retention policy requires
   otherwise.
5. Add indexes for Group/post identity, make/model/year, price, and timestamps.

Acceptance criteria:

- [ ] Empty database migrates to current schema and can roll back one revision.
- [ ] Repository creates, reads, updates, and lists every core entity.
- [ ] Foreign keys and uniqueness constraints reject orphaned or duplicate data.
- [ ] Database credentials are accepted only through secret-backed configuration.
- [ ] Integration tests run against an isolated database and clean up afterward.

Validation:

```bash
python3 -m pytest -q tests/integration/test_repository.py
```

---

### DB-002 — Implement idempotency, deduplication, and price history

Status: `BACKLOG`

Priority: P0

Dependencies: DB-001

Owner / branch / started: Unassigned

Context:

The same Facebook post will be observed repeatedly, may be edited, and may be
cross-posted into multiple Groups.

Instructions:

1. Use `(group_id, source_post_id)` as the primary source identity when available.
2. Add a documented fallback fingerprint for missing source IDs.
3. Preserve first-seen and last-seen timestamps.
4. Append price history only when the normalized or source price changes.
5. Detect likely cross-posts without collapsing distinct legitimate listings.

Acceptance criteria:

- [ ] Reprocessing identical input creates no duplicate post or price row.
- [ ] Edited text updates the source record and records the content hash change.
- [ ] A changed asking price creates exactly one history row.
- [ ] Similar listings in separate Groups remain separately traceable.
- [ ] Concurrency tests prove two workers cannot create duplicate identities.

Validation:

```bash
python3 -m pytest -q tests/integration/test_idempotency.py
```

---

### AUTH-001 — Add secure Playwright session loading

Status: `BACKLOG`

Priority: P0

Dependencies: SEC-001, ARC-001

Owner / branch / started: Unassigned

Context:

Member-only Groups require an authenticated browser session. Credentials and 2FA
must not be automated or stored by this application.

Instructions:

1. Load Playwright `storage_state` from a secrets-backed file or injected secret.
2. Provide a documented manual login/export procedure.
3. Validate file ownership/permissions and reject missing or malformed state.
4. Never log cookies, tokens, local storage, or the full session path in user
   responses.
5. Keep session state out of Git, fixtures, database, and Streamlit session state.
6. Define manual renewal and revocation procedures.

Acceptance criteria:

- [ ] An injected valid test storage state creates an authenticated context.
- [ ] Missing, malformed, or insecurely permissioned state fails before navigation.
- [ ] Logs and exceptions contain no cookie/token values.
- [ ] Repository secret scanning detects committed session-like files.
- [ ] Manual renewal and revocation are documented and tested with a nonproduction
  account.

Validation:

```bash
python3 -m pytest -q tests/unit/test_session_provider.py
```

---

### AUTH-002 — Detect session health, checkpoints, and access denial

Status: `BACKLOG`

Priority: P0

Dependencies: AUTH-001

Owner / branch / started: Unassigned

Context:

An expired session, login wall, checkpoint, or inaccessible Group must never be
misreported as an empty feed and must never trigger aggressive retries.

Instructions:

1. Define typed outcomes: authenticated, expired, checkpoint, CAPTCHA,
   unauthorized Group, removed content, transient navigation failure.
2. Detect outcomes using URL, visible controls, response status, and sanitized DOM
   signals.
3. Stop the run immediately for checkpoint/CAPTCHA/authentication outcomes.
4. Emit a human-action-required event without sensitive page content.
5. Make these outcomes non-retryable by automated retry code.

Acceptance criteria:

- [ ] Recorded fixtures for every outcome map to the correct typed result.
- [ ] Checkpoint/CAPTCHA/auth failures perform zero automatic retries.
- [ ] Empty authorized Groups remain distinguishable from denied Groups.
- [ ] Alerts identify account/run and reason without exposing session data.
- [ ] The worker cannot continue to another Group after an account-level challenge.

Validation:

```bash
python3 -m pytest -q tests/unit/test_access_detector.py
```

---

### TGT-001 — Implement strict Group target registry and URL validation

Status: `BACKLOG`

Priority: P0

Dependencies: SEC-001, ARC-001

Owner / branch / started: Unassigned

Context:

The existing URL check accepts any string containing `facebook.com`, creating
incorrect routing and potential SSRF-like behavior.

Instructions:

1. Define a configured allowlist containing stable Group ID, canonical URL,
   display name, enabled state, and collection policy.
2. Parse URLs structurally and allow only HTTPS Facebook hosts and recognized
   Group paths.
3. Reject credentials in URLs, alternate ports, redirects off allowlisted hosts,
   and arbitrary user-supplied targets.
4. Require an explicit authorization record for every enabled Group.

Acceptance criteria:

- [ ] Valid canonical Group URLs normalize to one Group identity.
- [ ] Page/profile URLs, lookalike domains, credentials, custom ports, and
  off-domain redirects are rejected.
- [ ] A valid but unconfigured Group cannot be collected.
- [ ] Disabled Groups are skipped with a recorded policy reason.
- [ ] Tests include malicious and malformed URL cases.

Validation:

```bash
python3 -m pytest -q tests/unit/test_group_targets.py
```

---

### ACQ-001 — Prove authenticated collection from one authorized Group

Status: `BACKLOG`

Priority: P0

Dependencies: AUTH-002, TGT-001, DOM-001

Owner / branch / started: Unassigned

Context:

This is the first product vertical slice. It should prove access and raw post
collection before adding scale, extraction, or dashboard features.

Instructions:

1. Navigate to one configured test Group using an injected session.
2. Verify Group identity and access state.
3. Collect a bounded first page of post containers and canonical permalinks.
4. Return a typed acquisition result with counts and diagnostics.
5. Do not parse vehicle fields in this task.

Acceptance criteria:

- [ ] A valid authorized session returns at least one source post from the approved
  test Group when posts are present.
- [ ] Every result carries Group identity, source post identity/permalink, and run
  identity.
- [ ] Invalid session and unauthorized Group tests produce typed stop outcomes.
- [ ] The worker closes browser resources after success and every failure path.
- [ ] No live test runs in default CI; it is explicitly gated and rate-budgeted.

Validation:

```bash
python3 -m pytest -q tests/integration/test_group_loader_recorded.py
RUN_LIVE_TESTS=1 python3 -m pytest -q tests/live/test_one_group.py
```

Live evidence must record counts and outcome, never private post text.

---

### ACQ-002 — Add bounded scrolling and incremental collection

Status: `BACKLOG`

Priority: P0

Dependencies: ACQ-001, DB-001

Owner / branch / started: Unassigned

Context:

Repeatedly scanning an entire feed is unreliable and creates unnecessary requests.
Collection should stop at known posts, date cutoffs, budgets, or stable feed end.

Instructions:

1. Implement maximum post, scroll, elapsed-time, and no-progress limits.
2. Stop when enough previously persisted post identities are encountered.
3. Track scroll rounds, unique containers, duplicates, and stop reason.
4. Persist a safe Group sync checkpoint only after a successful transaction.
5. Never infer completion solely from document height.

Acceptance criteria:

- [ ] Collection stops for each configured limit with a distinct reason.
- [ ] A second run over unchanged recorded input writes no new posts.
- [ ] A newly inserted top post is collected without rescanning the full fixture.
- [ ] Failed runs do not advance the durable checkpoint.
- [ ] Tests cover pinned posts, duplicate containers, and no-progress feeds.

Validation:

```bash
python3 -m pytest -q tests/unit/test_incremental_scroll.py
```

---

### ACQ-003 — Capture complete visible source-post data

Status: `BACKLOG`

Priority: P0

Dependencies: ACQ-002, SEC-001

Owner / branch / started: Unassigned

Context:

Price extraction needs complete visible listing text and attachment references,
not only engagement counts.

Instructions:

1. Expand visible “See more” content within bounded interaction limits.
2. Capture full visible text, timestamp, permalink, allowed author provenance,
   engagement, and attachment references.
3. Preserve original source strings separately from normalized fields.
4. Do not download media unless SEC-001 explicitly authorizes it.
5. Store parser-safe sanitized snapshots for approved test fixtures only.

Acceptance criteria:

- [ ] Long posts are complete rather than truncated when expansion is available.
- [ ] Text, permalink, timestamp, and Group identity are present for at least 90%
  of the approved representative fixture set.
- [ ] Missing optional fields do not drop an otherwise valid post.
- [ ] Media references are captured without leaking session query parameters into
  logs.
- [ ] Raw-content retention follows SEC-001.

Validation:

```bash
python3 -m pytest -q tests/integration/test_group_post_capture.py
```

---

### POL-001 — Implement collection budgets, backoff, and circuit breakers

Status: `BACKLOG`

Priority: P0

Dependencies: AUTH-002, TGT-001

Owner / branch / started: Unassigned

Context:

This policy protects account health and system reliability. It is not an evasion
mechanism.

Instructions:

1. Define global, per-account, and per-Group request/interaction budgets.
2. Serialize work for one account.
3. Retry only explicitly transient failures with bounded exponential backoff.
4. Open a circuit after repeated transient failures.
5. Stop immediately on authentication, checkpoint, CAPTCHA, or access-denied
   outcomes.
6. Make all limits configurable, conservative, and observable.

Acceptance criteria:

- [ ] One account cannot execute concurrent collection jobs.
- [ ] Budget exhaustion defers work without losing its checkpoint.
- [ ] Non-retryable outcomes make exactly one attempt.
- [ ] Transient retry count and maximum elapsed time are bounded.
- [ ] Circuit state and reset require an auditable event.
- [ ] Unit tests use a fake clock and make no real requests.

Validation:

```bash
python3 -m pytest -q tests/unit/test_collection_policy.py
```

---

### PARSE-001 — Create versioned selectors and sanitized golden fixtures

Status: `BACKLOG`

Priority: P0

Dependencies: ACQ-003, SEC-001

Owner / branch / started: Unassigned

Context:

Facebook markup changes and A/B tests make selectors a versioned dependency.
Current synthetic fixtures do not represent Group feeds.

Instructions:

1. Centralize semantic selectors in a versioned selector profile.
2. Create sanitized/consented fixtures for normal listing, long text, media,
   pinned post, edited post, empty Group, login wall, checkpoint, and layout
   variant.
3. Remove cookies, account identifiers, member identifiers, and unrelated text.
4. Add a documented fixture refresh process.
5. Track selector-profile version in scrape results.

Acceptance criteria:

- [ ] No parser module duplicates selector literals outside the registry.
- [ ] Fixture provenance and sanitization are documented.
- [ ] Secret and PII scans pass on all committed fixtures.
- [ ] Each required layout/failure state has a regression test.
- [ ] Changing selector profiles cannot silently reinterpret old fixture output.

Validation:

```bash
python3 -m pytest -q tests/fixtures tests/unit/test_selectors.py
```

---

### PARSE-002 — Parse complete GroupPost records

Status: `BACKLOG`

Priority: P0

Dependencies: PARSE-001, DOM-001

Owner / branch / started: Unassigned

Context:

Acquisition should produce browser output; parsing should deterministically map
that output to domain models without controlling the browser.

Instructions:

1. Parse source post ID, Group ID, permalink, text, time, allowed author field,
   engagement, edit state, and media references.
2. Return field-level parse diagnostics.
3. Quarantine structurally unrecognized posts instead of inventing values.
4. Preserve valid partial posts.
5. Deduplicate nested comment/article containers.

Acceptance criteria:

- [ ] Golden fixtures produce stable, reviewed `GroupPost` snapshots.
- [ ] Missing date or engagement does not remove valid listing text.
- [ ] Comments and nested articles are not emitted as top-level posts.
- [ ] Numeric abbreviations and locale-specific separators are tested.
- [ ] Parser failures include selector version and safe reason, not raw private
  content.
- [ ] Required-field recovery meets the ACQ-003 90% fixture target.

Validation:

```bash
python3 -m pytest -q tests/unit/test_group_post_parser.py
```

---

### PARSE-003 — Expand and parse comments when explicitly approved

Status: `BLOCKED`

Priority: P2

Dependencies: PARSE-002, SEC-001 product decision

Blocker:

Product/security must confirm that comments materially improve price comparison
and define their retention. This task is not part of the initial MVP.

Instructions:

1. If approved, define bounded comment count/depth and fields.
2. Expand comments only within collection budgets.
3. Capture “sold,” price change, and availability signals separately from general
   discussion.
4. Do not collect commenter profile details beyond approved provenance.

Acceptance criteria:

- [ ] Product decision and privacy basis are recorded.
- [ ] Comment expansion is bounded and independently configurable.
- [ ] Nested replies retain parent relationships.
- [ ] Sold/available signals include source comment and confidence.
- [ ] Disabling comments performs no comment-expansion interactions.

Validation:

```bash
python3 -m pytest -q tests/unit/test_comment_parser.py
```

---

### LST-001 — Build the labeled listing evaluation corpus

Status: `BACKLOG`

Priority: P0

Dependencies: PARSE-002, SEC-001

Owner / branch / started: Unassigned

Context:

Extraction accuracy cannot be judged from anecdotes. A representative labeled
corpus is required before selecting rules or model-assisted extraction.

Instructions:

1. Define labeling guidelines for listing/non-listing, year, make, model, trim,
   price, currency, mileage, unit, location, VIN, and sold state.
2. Label at least 100 representative posts across supported exotic makes and
   messy formats.
3. Include negative discussions, wanted ads, trades, lease/payment amounts,
   multiple vehicles, missing prices, and sold posts.
4. Keep private source text in approved access-controlled storage; commit only
   sanitized derived fixtures.
5. Produce a fixed evaluation split and inter-review disagreement log.

Acceptance criteria:

- [ ] Corpus has at least 100 records and the required edge cases.
- [ ] Every field has explicit unknown/not-applicable semantics.
- [ ] At least 20 records receive a second independent review.
- [ ] Disagreements are resolved or documented.
- [ ] Evaluation can run without live Facebook access or private credentials.

Validation: corpus summary reports class/field coverage without exposing post
content.

---

### LST-002 — Implement listing-versus-discussion classification

Status: `BACKLOG`

Priority: P0

Dependencies: LST-001

Owner / branch / started: Unassigned

Context:

Group feeds contain discussion, wanted ads, dealer promotions, events, and sold
posts. Only comparable sale listings should enter price analytics.

Instructions:

1. Start with deterministic indicators and explicit exclusion rules.
2. Distinguish for-sale, wanted, trade-only, sold, and discussion states.
3. Return confidence and reasons.
4. Route ambiguous posts to human review.

Acceptance criteria:

- [ ] Evaluation reports precision, recall, F1, and confusion matrix.
- [ ] For-sale precision is at least 95% on the fixed evaluation split.
- [ ] Wanted and trade-only posts do not enter price comparisons by default.
- [ ] Every decision includes machine-readable reasons and confidence.
- [ ] Thresholds are configuration, not hidden constants.

Validation:

```bash
python3 -m pytest -q tests/unit/test_listing_classifier.py
python3 -m listings.evaluate --task classification
```

---

### LST-003 — Extract vehicle and asking-price fields

Status: `BACKLOG`

Priority: P0

Dependencies: LST-002, DOM-001

Owner / branch / started: Unassigned

Context:

Listings use inconsistent expressions such as “$285k OBO,” “call for price,”
payments, multiple mileages, or model-specific shorthand.

Instructions:

1. Extract year, make, model, trim, asking price, currency, mileage/unit,
   location, and explicit VIN.
2. Maintain an approved exotic-make/model taxonomy with aliases.
3. Distinguish asking price from monthly payment, MSRP, modification cost, and
   price references in comments.
4. Preserve raw matched strings and character spans for audit.
5. Return per-field confidence and reason.

Acceptance criteria:

- [ ] Asking-price precision is at least 95% on the fixed evaluation split.
- [ ] Make/model/year exact-match F1 is at least 90%.
- [ ] Payment amounts and non-sale monetary values are not treated as asking price.
- [ ] Multiple-vehicle posts are either represented correctly or quarantined with
  a documented reason.
- [ ] Unknown fields remain unset.

Validation:

```bash
python3 -m pytest -q tests/unit/test_listing_extractor.py
python3 -m listings.evaluate --task extraction
```

---

### LST-004 — Normalize taxonomy, currency, mileage, and confidence

Status: `BACKLOG`

Priority: P0

Dependencies: LST-003

Owner / branch / started: Unassigned

Context:

Price comparison requires canonical vehicle identity, consistent units, and
traceable currency conversion.

Instructions:

1. Normalize make/model/trim aliases without overwriting source text.
2. Convert kilometers/miles while preserving source value and unit.
3. Convert supported currencies using a stored rate, source, and effective time.
4. Define listing-level confidence from field-level confidence.
5. Require human review below configurable thresholds.

Acceptance criteria:

- [ ] Normalization is deterministic and versioned.
- [ ] Round-trip tests preserve source values and conversion metadata.
- [ ] Currency conversion uses `Decimal` and records rate/source/time.
- [ ] Unsupported currency or ambiguous model remains unnormalized, not guessed.
- [ ] Re-normalizing old listings under a new version is supported and auditable.

Validation:

```bash
python3 -m pytest -q tests/unit/test_listing_normalizer.py
```

---

### LST-005 — Add optional model-assisted extraction fallback

Status: `BACKLOG`

Priority: P2

Dependencies: LST-004, SEC-001 approval

Owner / branch / started: Unassigned

Context:

Rules may not cover highly unstructured listings. External model use can expose
private Group content and therefore requires an explicit privacy decision.

Instructions:

1. Implement only after rules-based benchmark results justify it.
2. Use an approved model/provider and strict structured-output schema.
3. Minimize/redact input according to SEC-001.
4. Cache by sanitized content hash.
5. Validate output against domain types and deterministic constraints.
6. Keep the rules-only path functional.

Acceptance criteria:

- [ ] Security/privacy approval names the provider and permitted fields.
- [ ] Invalid or unavailable model output safely falls back to review.
- [ ] No credentials or unapproved personal data leave the trust boundary.
- [ ] Evaluation shows a material documented improvement over LST-004.
- [ ] Cost and request budgets are enforced and observable.

Validation:

```bash
python3 -m pytest -q tests/unit/test_model_fallback.py
```

---

### SYNC-001 — Build transactional incremental synchronization

Status: `BACKLOG`

Priority: P0

Dependencies: ACQ-003, PARSE-002, DB-002, POL-001

Owner / branch / started: Unassigned

Context:

The sync service coordinates acquisition, parsing, persistence, checkpoints, and
safe failure behavior.

Instructions:

1. Create one scrape run per Group attempt.
2. Persist posts and checkpoint atomically.
3. Quarantine parse failures without failing valid posts unless quality thresholds
   are breached.
4. Make reruns idempotent.
5. Record explicit outcome and stop reason.

Acceptance criteria:

- [ ] Successful run commits posts and checkpoint together.
- [ ] Failure before commit leaves prior checkpoint unchanged.
- [ ] Replaying the same acquisition result changes no source state.
- [ ] Quality below configured recovery threshold fails the run and alerts.
- [ ] Run records contain counts, durations, versions, and safe failure details.

Validation:

```bash
python3 -m pytest -q tests/integration/test_sync_service.py
```

---

### JOB-001 — Add background worker and scheduler

Status: `BACKLOG`

Priority: P1

Dependencies: SYNC-001

Owner / branch / started: Unassigned

Context:

Collection must not occur in a web request. A scheduler should enqueue authorized
Groups, while one account-scoped worker processes them serially under policy.

Instructions:

1. Select a durable queue/scheduler consistent with ARC-001.
2. Enqueue idempotent Group sync jobs.
3. Enforce one active job per account and one per Group.
4. Support pause, resume, disable, and manual approved refresh.
5. Handle graceful shutdown without checkpoint corruption.

Acceptance criteria:

- [ ] Dashboard reads cannot launch browser work.
- [ ] Duplicate enqueues collapse to one active Group job.
- [ ] Worker restart safely resumes or retries only eligible work.
- [ ] Disabled Groups and open circuits are not executed.
- [ ] Job state and next eligible run are queryable.

Validation:

```bash
python3 -m pytest -q tests/integration/test_worker.py
```

---

### CMP-001 — Implement comparable-price queries

Status: `BACKLOG`

Priority: P0

Dependencies: LST-004, DB-002

Owner / branch / started: Unassigned

Context:

The product value is comparison across equivalent vehicles, not engagement
charts.

Instructions:

1. Define comparability by canonical make/model, year range, trim, mileage range,
   currency, listing state, and data confidence.
2. Return count, minimum, median, percentile range, and source-linked listings.
3. Exclude wanted, sold/inactive, ambiguous, and low-confidence records by default.
4. Make every aggregate traceable to included source listings.
5. Handle small sample sizes explicitly.

Acceptance criteria:

- [ ] Query results are deterministic on a seeded dataset.
- [ ] Median and percentile calculations use only eligible records.
- [ ] Filters for Group, time range, year, trim, mileage, and currency work.
- [ ] Results disclose sample count and exclude reasons.
- [ ] Every displayed listing links to its Facebook permalink.
- [ ] Tests cover outliers, missing price, mixed currency, and one-record samples.

Validation:

```bash
python3 -m pytest -q tests/integration/test_comparison_service.py
```

---

### API-001 — Define application-facing service API

Status: `BACKLOG`

Priority: P1

Dependencies: CMP-001, JOB-001

Owner / branch / started: Unassigned

Context:

The dashboard needs stable query and control interfaces without importing
Playwright, parser internals, or database sessions.

Instructions:

1. Expose Group status, listing search, comparison, review, and approved refresh
   operations.
2. Enforce authorization at the service boundary.
3. Add pagination and bounded filters.
4. Return typed DTOs that do not expose secrets or raw private HTML.

Acceptance criteria:

- [ ] UI can perform all supported workflows through the service API only.
- [ ] Unauthorized Group access returns a consistent denial.
- [ ] Pagination and maximum result sizes are enforced.
- [ ] Browser/session objects never cross the API boundary.
- [ ] Contract tests cover compatibility and error responses.

Validation:

```bash
python3 -m pytest -q tests/contract/test_application_api.py
```

---

### UI-001 — Replace Page engagement UI with listing comparison dashboard

Status: `BACKLOG`

Priority: P1

Dependencies: API-001

Owner / branch / started: Unassigned

Context:

The current Streamlit UI asks for arbitrary Page URLs and runs scraping
synchronously. The target UI should query stored listings and show collection
freshness.

Instructions:

1. Remove arbitrary scrape URL input from the product path.
2. Add allowlisted Group selector, vehicle filters, comparison summary, listing
   table, confidence, freshness, and source links.
3. Clearly distinguish source price from normalized comparison price.
4. Show stale data and collection failures without exposing sensitive diagnostics.
5. Keep an authorized manual-refresh action that enqueues rather than scrapes.

Acceptance criteria:

- [ ] Loading/refreshing UI opens no Playwright process and contacts no Facebook
  endpoint.
- [ ] Users can filter and compare by required vehicle fields.
- [ ] Every result shows source Group, observed time, confidence, and permalink.
- [ ] Empty, stale, loading, failed, and access-denied states are tested.
- [ ] CSV export uses authorized filtered data and `text/csv`.

Validation:

```bash
python3 -m pytest -q tests/ui
```

---

### UI-002 — Add human review and correction workflow

Status: `BACKLOG`

Priority: P1

Dependencies: UI-001, LST-004

Owner / branch / started: Unassigned

Context:

Ambiguous listings should be corrected rather than silently excluded or guessed.
Corrections must not destroy the original extraction.

Instructions:

1. Add queue for low-confidence and quarantined listings.
2. Permit authorized field correction, confirm/reject, and reason.
3. Preserve original machine output and correction audit trail.
4. Allow corrected examples to feed evaluation without exposing private data in
   Git.

Acceptance criteria:

- [ ] Original and corrected values remain separately queryable.
- [ ] Every correction records actor, time, field, old/new value, and reason.
- [ ] Unauthorized users cannot view or modify review data.
- [ ] Confirmed corrections affect comparisons without rewriting source posts.
- [ ] Review queue can be filtered by reason and confidence.

Validation:

```bash
python3 -m pytest -q tests/integration/test_review_workflow.py
```

---

### OBS-001 — Add structured logs, metrics, alerts, and health checks

Status: `BACKLOG`

Priority: P0

Dependencies: QLT-001, SYNC-001, JOB-001

Owner / branch / started: Unassigned

Context:

DOM changes and account challenges must be visible before they silently corrupt
price data.

Instructions:

1. Emit structured logs keyed by run, Group, outcome, parser/extractor version,
   duration, and counts.
2. Redact session and private post content.
3. Add metrics for access outcomes, post recovery, parse/extraction confidence,
   job latency, retries, circuit state, and database errors.
4. Alert on checkpoints, authentication expiry, sharp recovery drops, repeated
   parser quarantine, and stale Groups.
5. Add liveness and readiness checks that do not contact Facebook.

Acceptance criteria:

- [ ] Logs contain correlation IDs and no secrets/private text.
- [ ] A simulated checkpoint sends one actionable alert.
- [ ] A fixture-induced parser regression crosses the configured alert threshold.
- [ ] Health checks distinguish process alive from dependencies ready.
- [ ] Dashboard exposes safe last-run/freshness status.

Validation:

```bash
python3 -m pytest -q tests/unit/test_observability.py
```

---

### REL-001 — Validate resilience and recovery behavior

Status: `BACKLOG`

Priority: P1

Dependencies: OBS-001, POL-001, JOB-001

Owner / branch / started: Unassigned

Context:

The system must fail safely during browser crashes, network interruption, markup
changes, database errors, and worker restarts.

Instructions:

1. Add deterministic fault injection at browser, parser, repository, and worker
   boundaries.
2. Verify cleanup, retry eligibility, circuit behavior, and checkpoint integrity.
3. Define recovery runbooks.
4. Test backup/restore for listing and price-history data.

Acceptance criteria:

- [ ] Browser crash releases context and does not advance checkpoint.
- [ ] Database failure rolls back the complete run transaction.
- [ ] Worker termination does not create duplicate posts after restart.
- [ ] Markup regression quarantines/fails rather than publishing fabricated values.
- [ ] Backup restore reproduces seeded comparison results.
- [ ] Recovery commands and escalation paths are documented.

Validation:

```bash
python3 -m pytest -q tests/resilience
```

---

### DEP-001 — Containerize and secure deployment

Status: `BACKLOG`

Priority: P1

Dependencies: REL-001, SEC-001

Owner / branch / started: Unassigned

Context:

Playwright requires a reproducible browser environment. Worker, scheduler, web
app, and database have different privileges and scaling behavior.

Instructions:

1. Build pinned application images from an appropriate Playwright-compatible base.
2. Run web, worker, and scheduler as separate least-privilege processes.
3. Inject secrets at runtime and mount session state read-only where possible.
4. Add network egress restrictions, resource limits, health checks, and persistent
   database storage.
5. Document deployment, rollback, session renewal, backup, and incident response.

Acceptance criteria:

- [ ] Fresh deployment starts from documented commands with pinned artifacts.
- [ ] No secret is present in image layers, repository, logs, or build output.
- [ ] Web process cannot directly access session material unless architecture
  explicitly requires it.
- [ ] Resource limits prevent concurrent browser exhaustion.
- [ ] Rollback and database restoration are demonstrated in staging.
- [ ] Production readiness review signs off security and operational runbooks.

Validation: image scan, secret scan, staging smoke test, backup/restore exercise.

---

### E2E-001 — Complete end-to-end product acceptance

Status: `BACKLOG`

Priority: P0 release gate

Dependencies: DEP-001, UI-002, CMP-001

Owner / branch / started: Unassigned

Context:

This is the release gate for the complete authorized Group-to-comparison flow.

Instructions:

1. Run a controlled staging sync against an approved test Group.
2. Verify source collection, persistence, extraction, normalization, comparison,
   review, and audit.
3. Exercise expired-session, checkpoint, parser-regression, and database-failure
   paths.
4. Record aggregate evidence only; do not copy private post content into tickets.

Acceptance criteria:

- [ ] One approved Group sync produces traceable listings and comparison output.
- [ ] At least 90% of representative posts recover required source fields.
- [ ] For-sale precision is at least 95%; make/model/year F1 is at least 90%;
  asking-price precision is at least 95% on the fixed evaluation corpus.
- [ ] Re-running unchanged input creates no duplicates or extra price history.
- [ ] Challenge detection stops collection with zero automated retries.
- [ ] Dashboard makes no live Facebook calls.
- [ ] Security, privacy, product, and operational owners approve release.

Validation: signed staging acceptance report with commit, image digest, migration,
test report, aggregate quality metrics, and known limitations.

## 10. Program-wide acceptance criteria

The product is not “reliable” based only on a successful demonstration. Release
requires all of the following:

- Source-post required-field recovery of at least 90% on representative approved
  fixtures.
- At least 95% precision for for-sale classification.
- At least 95% precision for asking price.
- At least 90% exact-match F1 for make/model/year.
- Idempotent reruns with no duplicate source posts or price-history events.
- Zero automatic retries after checkpoint, CAPTCHA, authentication expiry, or
  access denial.
- No browser activity initiated by dashboard reads.
- No session material, private post text, or secret-bearing media URLs in logs.
- All comparisons traceable to source listings and extraction versions.
- Documented retention, deletion, re-authentication, rollback, and incident
  procedures.

These thresholds may change only through a recorded product/engineering decision.

## 11. Decision log

Add decisions chronologically. Do not rewrite prior decisions; supersede them.

| ID | Date | Status | Decision | Rationale / consequences |
|---|---|---|---|---|
| DEC-001 | 2026-07-10 | Accepted | Build a separate Group/listing pipeline rather than overloading the Page scraper. | Preserves compatibility and creates clear domain boundaries. |
| DEC-002 | 2026-07-10 | Accepted | Use legitimate session state and stop on access challenges; do not implement evasion mechanisms. | Reduces account/security risk and creates auditable behavior. |
| DEC-003 | 2026-07-10 | Accepted | Dashboard reads persisted data; browser collection runs only in background workers. | Prevents request amplification and improves reliability. |
| DEC-004 | 2026-07-10 | Superseded | Use PR #2 as the canonical baseline and supersede PR #1 after verification. | Verification found that both branches diverged after the shared P0 commit; DEC-006 records the consolidation choice. |
| DEC-005 | 2026-07-10 | Proposed | PostgreSQL is the production store; SQLite may be a local adapter. | Requires confirmation in ARC-001. |
| DEC-006 | 2026-07-10 | Accepted | Merge all PR #2 hardening commits into PR #1 and use PR #1 as the canonical baseline. | PR #1 already held the canonical work log; merging the complete hardening branch produced one superset without dropping either branch's work. PR #2 is explicitly superseded. |

Decision template:

```text
| DEC-NNN | YYYY-MM-DD | Proposed/Accepted/Superseded | Decision | Rationale and consequences |
```

## 12. Risk register

| ID | Risk | Likelihood / impact | Mitigation | Trigger / owner |
|---|---|---|---|---|
| R-001 | Facebook markup changes break recovery. | High / High | Versioned selectors, golden fixtures, recovery metrics, quarantine. | Recovery falls below threshold / parser owner |
| R-002 | Account receives checkpoint or restriction. | Medium / High | Conservative budgets, one legitimate session, immediate stop, human re-auth. | Access detector outcome / operations |
| R-003 | Session storage is leaked. | Low / Critical | Secret vault, least privilege, read-only mount, redacted logs, rotation runbook. | Secret scan or access anomaly / security |
| R-004 | Private Group data is retained or exposed unnecessarily. | Medium / Critical | Data minimization, encryption, RBAC, retention/deletion, no private fixtures in Git. | Audit finding / privacy owner |
| R-005 | Extraction publishes incorrect prices. | Medium / High | Labeled benchmark, confidence, review queue, traceable source spans. | Accuracy below release threshold / ML-parser owner |
| R-006 | Duplicate/reposted listings distort comparisons. | High / Medium | Source identity, fingerprints, idempotency, cross-post linkage. | Duplicate metric spike / persistence owner |
| R-007 | Currency or unit conversion creates misleading comparisons. | Medium / High | Decimal math, stored rate/source/time, source values retained. | Comparison discrepancy / domain owner |
| R-008 | Browser workers exhaust infrastructure. | Medium / High | Serialized account work, queue, resource limits, circuit breaker. | Resource saturation / operations |
| R-009 | Platform terms or organizational policy prohibit intended use. | Unknown / Critical | Complete SEC-001 and obtain approval before production collection. | Legal/security review / product owner |
| R-010 | Two overlapping PRs create divergent baselines. | Low / Medium | Resolved by BASE-001: PR #1 is canonical and PR #2 is marked superseded. Reopen if new work lands on PR #2. | New changes land on superseded branch / lead engineer |

## 13. Open product decisions

These must be resolved in SEC-001 or the referenced task:

1. Are comment bodies required, or are post text and engagement counts sufficient?
2. May media be downloaded, or only source references retained?
3. Is author display name necessary for dealer/private-seller analysis?
4. Is VIN collection required and permitted?
5. Which Groups are approved, and who owns authorization records?
6. Which currencies and geographic markets are in the first release?
7. Which exotic makes/models define the initial taxonomy?
8. What freshness target is required for price comparison?
9. Who may view raw source posts versus normalized listings?
10. What retention period applies to raw posts, media references, and derived
    listing history?

## 14. Work-session log

Append one entry for each completed or blocked work session.

### LOG-0001 — Architecture and execution backlog

Date: 2026-07-10

Task: PLAN-001

Owner: Cursor agent

Branch: `cursor/p0-scraper-refactor-2833`

Initial commit: `abfa649`

PR: <https://github.com/andretg12/scraper/pull/1>

Outcome: Completed

Summary:

- Reviewed current modular refactor and both open draft PRs.
- Confirmed current implementation remains a public Page engagement scraper.
- Defined target architecture, guardrails, dependency map, executable task
  backlog, acceptance criteria, decision log, risk register, and handoff process.

Files changed:

- `WORKLOG.md`
- `README.md`

Validation:

- `git diff --check HEAD^ HEAD` — passed.
- `python3 -m compileall -q src web_app.py tests` — passed.
- Work-log audit — 33 task sections and 33 acceptance-criteria sections.
- README link audit — `WORKLOG.md` target exists.
- `python3 -m pytest -q` — not run because pytest is not installed in the
  current environment; dependency setup is part of QLT-001.

Remaining risks:

- Canonical PR/branch remains unresolved until BASE-001.
- Environment dependencies must be installed before pytest can run.

### LOG-0002 — Canonical baseline consolidation

Date: 2026-07-10

Task: BASE-001

Owner: Cursor agent

Branch: `cursor/p0-scraper-refactor-2833`

Canonical merge commit: `574b23f`

Canonical PR: <https://github.com/andretg12/scraper/pull/1>

Superseded PR: <https://github.com/andretg12/scraper/pull/2>

Outcome: Completed

Context:

- PR #1 and PR #2 shared P0 commit `5712dd7` and then diverged.
- PR #1 added the engineering work log.
- PR #2 added session support, scrape diagnostics, logging, parser hardening, UI
  diagnostics, and review fixes.

Changes:

- Merged the complete PR #2 branch into PR #1 with no unresolved conflicts.
- Preserved the README work-log link and session documentation.
- Marked PR #2 as superseded and directed new work to PR #1.
- Updated program status, task readiness, decision DEC-006, and risk R-010.

Acceptance evidence:

- Canonical branch contains both sides of the divergence and merge commit
  `574b23f`.
- PR #2 title/body explicitly mark it superseded.
- `config/facebook_storage.json` is excluded by `.gitignore`; the committed
  example contains placeholder values only.
- Working tree was clean after merge and validation.

Validation:

- `python3 -m pip install --user -r requirements.txt` — passed.
- `python3 -m pip check` — no broken requirements.
- `python3 -m compileall -q src web_app.py tests` — passed.
- `python3 -m pytest -q` — 6 passed.
- `git check-ignore -v --no-index config/facebook_storage.json` — matched
  `.gitignore`.

Decisions:

- DEC-004 superseded by DEC-006.

Remaining risks / follow-up:

- QLT-001 must add deterministic dependency locking and required CI checks.
- The baseline remains a Page scraper; Group product work begins only after the
  ready architecture and security tasks.

### Work-session entry template

```text
### LOG-NNNN — Short outcome

Date: YYYY-MM-DD
Task: TASK-ID
Owner:
Branch:
Commit:
PR:
Outcome: Completed / Blocked / Partial

Context:

Changes:
- Files and behavior

Acceptance evidence:
- Criterion -> evidence

Validation:
- Command -> result

Decisions:
- DEC-NNN or “None”

Remaining risks / follow-up:
- Concrete next action
```

## 15. Handoff checklist

Before another engineer or agent takes over, verify:

- [ ] Task status, owner, branch, commit, and PR are current.
- [ ] Working tree is clean.
- [ ] Changes are committed and pushed.
- [ ] Acceptance evidence and exact validation commands are recorded.
- [ ] No secrets, sessions, or unauthorized private content are present.
- [ ] Migrations and configuration changes are documented.
- [ ] New risks and decisions are added to the appropriate logs.
- [ ] Blockers name the required decision or external action.
- [ ] The next dependency-ready task is identifiable.
