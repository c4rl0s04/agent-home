# Engineering capabilities — Agent Home 2.0

This is the initial assessment of every capability in the pinned [Hardment general catalog](hardment.md), compared with Agent Home at `93ab9e25f300253d9784eaa8b3958e137236ac76`. It is a knowledge map, not a policy file automatically loaded into every coding session. [capabilities.yaml](capabilities.yaml) holds all 348 individual assessments; the Agent Home 2.0 roadmap owned implementation status (removed 2026-12-17; see Git history). The existing [project standard](../skills/start-project/references/standard.md) remains authoritative until revised and approved.

## Results (first-pass repository assessment, 2026-12-15)

| Dimension | Total | Documented | Partial | Planned | Known |
| --- | ---: | ---: | ---: | ---: | ---: |
| Requirements | 13 | 8 | 3 | 1 | 1 |
| Organization | 12 | 6 | 4 | 1 | 1 |
| Verification | 49 | 21 | 12 | 14 | 2 |
| Protection | 15 | 3 | 4 | 7 | 1 |
| Security | 10 | 4 | 3 | 2 | 1 |
| Change management | 11 | 8 | 2 | 1 | 0 |
| Integration and delivery | 12 | 3 | 4 | 5 | 0 |
| Operations and maintenance | 10 | 3 | 2 | 2 | 3 |
| Agent work | 64 | 20 | 20 | 16 | 8 |
| Cost and learning | 12 | 1 | 3 | 5 | 3 |
| Foundations and vocabulary | 33 | 18 | 9 | 2 | 4 |
| Tools | 66 | 18 | 5 | 6 | 37 |
| Method variations | 22 | 2 | 6 | 3 | 11 |
| Cross-project knowledge | 19 | 2 | 7 | 3 | 7 |
| **Total** | **348** | **117** | **84** | **68** | **79** |

No capability is classified Enforced in this pass: this is a conservative evidence threshold, not a claim that nothing works. Documented means an applicable practice exists in repository instructions, templates or skills, not that every project implements it. Partial means an existing mechanism needs improvement or evidence. Planned means the roadmap explicitly addresses the gap, not an installed control. Known means retain awareness and evaluate only when triggered. Not applicable is a project-specific decision, not a global deletion. Review status and actual effectiveness separately.

Priority counts: 78 P0, 74 P1, 79 P2/conditional, 117 maintain. These are capability records, not 348 separate implementation tasks; many share the same roadmap task.

## What to preserve

- Product discovery and incremental adoption: shape-idea, start-project, real repository commands, small S/M/L changes.
- Proportional DDD: common language, domain invariants, bounded contexts and ADRs when needed.
- SDD: OpenSpec as a single behavior source, explicit proposed deltas, testable scenarios and approved plan.
- TDD: small vertical slices, independent expected results, intended Red/Green evidence, regression, characterization and public test seams.
- Review: spec/standard comparison, independent model review when useful, owner ratification and candidate-specific delegated merge.
- Shared instructions and environment inventory, not a new custom agent platform.

## Priority gaps, concrete outcomes and evidence

| Area | Capability examples | Outcome to design | How to prove it |
| --- | --- | --- | --- |
| Intent and authority | CAP-0006, CAP-0013, CAP-0089, CAP-0094 | Versioned original request, decisions, stable requirement/scenario IDs and owner approval | Changed approved artifact invalidates approval; missing IDs or links fail structural checks |
| Progressive test contract | CAP-0028, CAP-0030, CAP-0060, CAP-0079, CAP-0080 | Approved test oracle and manifest, protected fixtures/runner, cumulative regression, risk-based mutation | Unauthorized deletion/expected-value edit rejected; deliberately broken invariant makes test fail |
| Enforcement | CAP-0041, CAP-0086, CAP-0087, CAP-0116, CAP-0122 | Role/phase permissions, pre-edit hooks, trusted CI, integration gate | Exercise direct file, shell, Git, MCP and worker paths; verified candidate and stale approval tests |
| Quality and security | CAP-0004, CAP-0045, CAP-0104, CAP-0108, CAP-0129 | Measurable quality criteria, abuse cases, resolved dependency inventory | Relevant boundary/concurrency/authorization tests and measured environment; audit metadata and triage |
| Delivery and operation | CAP-0112, CAP-0115, CAP-0117, CAP-0120, CAP-0123 | Same-candidate spec synchronization, reproducibility, safe lifecycle, recovery | Clean clone, real readiness/shutdown, migration/restore/rollback for applicable risks |
| Context and cost | CAP-0135, CAP-0162, CAP-0179, CAP-0199, CAP-0207 | Durable handoff, scoped roles, reliable model/cost reporting and budget bounds | Fresh-session replay, actual telemetry when exposed, controlled failure/blocked handoff |
| Knowledge and evolution | CAP-0197, CAP-0204, CAP-0343, CAP-0345 | Reviewed lessons linked to source, rebuildable derived indexes, single authority | Provenance, link validation and regeneration; no automatic policy edits |

The policy must distinguish behavior change, defect repair and behavior-preserving refactor. Do not require fake specification edits to satisfy a path-based hook. Any trusted verifier and approval record must be outside the implementer's unilateral control. Hook events and sandbox semantics are runtime/version-specific. Exact hosted protections depend on GitHub settings and identity, currently unverified.

## Applying the knowledge map

At project discovery choose a provisional profile; for each significant change inspect applicable quality/security/operational dimensions. All projects follow a proportional core, not every technique. Risk-triggered practices (API contracts, migrations, event schemas, property tests, mutation tests, recovery) apply only where relevant. Critical assurance techniques (formal proof, GSN, supply-chain attestations) are available to consider, not automatic requirements. Alternative tools (Spec Kit, Kiro, BMAD, Conductor, Tessl, custom runtimes) are known but not installed or adopted; avoid duplicating OpenSpec.

During M2 use the 78 P0 records to define architecture and prioritize M3/M4, and the 74 P1 records to scope subsequent improvements. Keep alternative tooling and specialized techniques in the knowledge reference until a project supplies a genuine need. Review decisions for overlap and merge related tasks, not skills for each capability.

## Evidence and how to maintain the inventory

Every entry has the pinned ID/dimension, source title, proposed applicability, current coverage, decision, priority, existing mechanism aliases, roadmap task IDs, individual assessment and evidence-level note. The aliases point to actual files inspected at the baseline revision. Roadmap references denote planned work rather than current evidence. Source-piece IDs are traceability references, not endorsement or activation. The applicability and prioritization judgments are proposed for owner review; update them when project risk or evidence changes.

The catalog was independently checked against its canonical digest. Inventory generation verified complete unique ID coverage and all mapped roadmap task IDs and mechanism aliases; re-read validation checks the committed data. No live runtime, source-asset security audit of all pieces, GitHub protection configuration, or cross-project behavior has been verified here.

When updating to a new upstream version, compare added/removed/changed IDs, re-evaluate affected mappings, preserve provenance and obtain review; do not auto-import instructions. For an Enforced status attach a reproducible result and trusted boundary, version, paths and residual limitations. 
