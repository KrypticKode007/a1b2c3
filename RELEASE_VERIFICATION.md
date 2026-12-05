# Release verification

This document defines the repeatable software gate and the separate checks
needed before distributing a candidate. A green automated test suite verifies
only the behavior covered by those tests; it does not certify privacy,
security, product quality, or physical hardware safety.

## Reproduce the workstation software gate

From the repository root, install the project and development dependencies in
an isolated environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements.txt
make verify-release
```

`make verify-release` runs:

1. `python3 -m pytest -q` — the Python test suite.
2. `make test` — compiles and runs the C++ NCC engine tests.

The command exits nonzero if either stage fails. Use the same command on the
exact commit proposed for release. The Linux and macOS CI workflows run this
gate on pull requests, pushes to `main`, and `v*` tags.

For the isolated software-generation criteria, run:

```bash
python3 -m pytest -q tests/test_evolution_sandbox.py
```

The Linux release suite also tests the self-patch review sandbox. On Linux,
those tests require `bubblewrap`, `prlimit`, and a Python environment whose
base prefix is under `/usr`. The Linux CI workflow uses a virtual environment
built from the system Python to satisfy this boundary. On macOS, the
Linux-specific sandbox tests are skipped.

For focused self-patch review tests, run:

```bash
python3 -m pytest -q tests/test_self_patch_review.py
```

The feature itself remains a separate trust boundary: use only the documented
Linux bubblewrap sandbox, and fail closed if required isolation tools are
unavailable.

## Pass criteria

The software gate is **PASS** only when:

- The full Python suite exits with status 0.
- The C++ test binary builds and all C++ tests exit with status 0.
- The same commit is the one reviewed and proposed for distribution.
- Required platform workflows are green for that commit.

A distribution candidate is **GO** only after the software gate passes and
the release owner also records:

- A successful clean-install and basic-task smoke test on the supported
  workstation target.
- No unresolved known critical regression.
- A previous known-good version and a restorable backup/rollback path.
- Separate Android or hardware evidence if those targets are included.

## Fail criteria and response

Any nonzero test result, required CI failure, incomplete target smoke test, or
unresolved critical regression is **FAIL / NO-GO**:

1. Stop promotion and do not distribute the candidate.
2. Preserve the failing commit, logs, and test output for diagnosis.
3. Fix the issue on a new reviewed change; do not relabel or overwrite a
   known-good tag.
4. Rerun the complete gate and affected target checks against the new exact
   commit.
5. Record the new result in the release checklist.

For a regression found after rollout, stop further distribution, reinstall
the previous known-good version, restore the pre-upgrade data backup if
needed, and preserve the failed candidate and diagnostics.

## Platform-specific evidence

- **macOS workstation:** clean install, launch, basic assistant interaction,
  local memory persistence after restart, and clean shutdown.
- **Linux workstation:** use the documented experimental setup; record the
  machine and configuration tested.
- **Android:** the workflow produces a debug APK candidate only. Install and
  test it on each intended device; a successful APK build is not device
  acceptance or production sign-off.
- **Robotics:** automated tests and loopback fixtures are not hardware
  validation. Conduct supervised hardware-in-the-loop testing with an
  independent emergency stop before any physical use.

## Result record

Copy this section into the candidate's release record and fill every field.
Do not mark unrun checks as passed.

```text
Candidate/tag:
Commit:
Verification date:
Python gate: PASS / FAIL / NOT RUN
C++ gate: PASS / FAIL / NOT RUN
Linux CI: PASS / FAIL / NOT RUN / NOT APPLICABLE
macOS CI: PASS / FAIL / NOT RUN / NOT APPLICABLE
Workstation smoke test: PASS / FAIL / NOT RUN
Android device test: PASS / FAIL / NOT RUN / NOT APPLICABLE
Hardware test: PASS / FAIL / NOT RUN / NOT APPLICABLE
Known critical issues:
Backup and rollback target:
Evidence links/log locations:
Overall decision: GO / NO-GO
Reviewer:
```

## Milestone 15 & Cross-Platform Smoke Verification (2026-12-05)

* **Workstation Suite (`make verify-release`):** Passed (`144 passed, 3 skipped` + C++11 `auren_ncc_engine` unit tests).
* **Static & Security Gate (`BugShield`):** `SHIELD_GREEN` (`0` issues across all tracked Python and C++11 files).
* **Live Endpoints Verified:** MacBook HUD (`127.0.0.1:8765`), Android Termux Pocket HUD (`127.0.0.1:8777`), `/phone-pad` gesture bridge, and `scripts/esp32_serial_bridge.py`.
