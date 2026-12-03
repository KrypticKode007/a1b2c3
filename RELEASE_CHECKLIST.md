# Candidate release go/no-go checklist

Use one copy of this checklist for each candidate. A blank, pending, or
unavailable item is not a pass. Follow [RELEASE_VERIFICATION.md](RELEASE_VERIFICATION.md)
for exact test commands and failure handling.

## Candidate record

- Candidate/tag:
- Commit SHA:
- Date:
- Release owner:
- Intended platforms:
- Previous known-good version:
- Backup location and restore procedure:

## Verification gates

| Gate | Result (PASS / FAIL / NOT RUN / N/A) | Evidence |
| --- | --- | --- |
| Python tests | | |
| C++ tests | | |
| Linux CI | | |
| macOS CI | | |
| Clean workstation install and smoke test | | |
| Android device test, if included | | |
| Supervised hardware test, if included | | |

## Review

- [ ] Exact candidate commit is the one tested.
- [ ] No known critical regressions remain.
- [ ] User-facing claims match the verified capabilities and limitations.
- [ ] Backup and rollback route are available.
- [ ] Platform-specific evidence is complete for every advertised target.
- [ ] Licensing, packaging, and support terms are ready if this is a paid offer.

## Decision

- [ ] **GO** — every required gate passed and evidence is recorded.
- [ ] **NO-GO** — a required gate failed, is unrun, or has unresolved risk.

Decision rationale:

Follow-up owner and action:

Date of decision:
