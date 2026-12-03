# Auren business overview

## Executive summary

Auren is an experimental, source-available local assistant project. Its
near-term product hypothesis is a workstation tool for technically capable
users who want to explore local model inference, document retrieval, and
inspectable assistant state. The macOS workstation is the first milestone;
Linux, Android, and robotics remain experimental or require separate
validation.

This is a planning brief, not evidence of product-market fit, a revenue
forecast, an investment offer, or a commercial license. No paid storefront or
price is currently published.

## Problem and proposed value

Some developers and privacy-conscious users want to experiment with assistant
workflows on their own machines, retain local working state, and inspect where
some answers and observations came from. Auren proposes to make those
experiments accessible in one workstation application with local model
support, document retrieval, and explicit limits around evidence and
experimental perception.

The value proposition to validate is: **a convenient, inspectable local
assistant prototype for workstation experimentation**. It is not a promise of
correct answers, complete privacy, or safe autonomous behavior.

## Customer hypotheses

1. Technically capable individuals may value a local-first assistant with
   document and memory workflows.
2. Developers and researchers may value an inspectable prototype for studying
   retrieval, attention, and model routing.
3. Robotics hobbyists may use selected software components for supervised
   experiments, after device-level validation.

These segments are hypotheses. No market size, conversion rate, customer
interview result, or willingness-to-pay evidence is asserted here.

## Product scope and maturity

| Area | Current characterization | Evidence needed before stronger claims |
| --- | --- | --- |
| macOS workstation | First supported milestone in project documentation | Clean-install smoke tests on supported machines |
| Local inference and memory | Implemented prototype; local Ollama is the default path | Configuration review and repeatable data-handling tests |
| Linux workstation | Experimental | Targeted installation and reliability testing |
| Android | Debug build candidate only | Install, compatibility, privacy, and usability testing on intended devices |
| Robotics / physical actuation | Experimental; not safety-certified | Supervised hardware-in-the-loop tests, independent emergency stop, hazard review |
| Commercial package | Not currently offered | Packaging, licensing, support, and customer validation |

## Business model to evaluate

Possible future models include individual commercial licenses, paid support, or
custom integration work. These are options to test, not offers currently
available. The repository license describes non-commercial evaluation use and
requires a separate paid commercial license for commercial use; the final
commercial terms and purchase channel are not published. See [PRICING.md](PRICING.md).

Before setting prices, estimate packaging and maintenance costs, validate the
target use case with prospective users, and define exactly what support and
updates include.

## Go-to-market sequence

1. Keep the current release as a clearly labeled developer preview.
2. Recruit a small opt-in workstation pilot; record platform, task success,
   setup friction, crashes, and support effort without collecting sensitive
   user content.
3. Fix launch-blocking defects and document known limitations.
4. Validate demand and support economics before publishing a paid offer.
5. Keep Android and hardware-dependent promotion gated on separate device
   evidence and safety review.

## Success measures for a pilot

Set a fixed pilot period and sample size before starting. Track:

- First-run setup completion rate and median setup time.
- Completion rate for a small, defined set of assistant/document tasks.
- Crash-free sessions and reproducible high-severity defects.
- User-reported usefulness and willingness to continue using the tool.
- Support hours per participant and recurring setup problems.

Define numerical targets with pilot participants before interpreting results.
Do not describe a small opt-in sample as representative market validation.

## Principal risks and controls

- **Incorrect or overconfident output:** keep evidence limits visible; test
  response behavior; do not market the assistant as authoritative.
- **Privacy/configuration mismatch:** local inference is the default, but
  configurable providers may be external; explain configuration and data
  boundaries.
- **Physical safety:** keep hardware features experimental; require supervised
  device testing and independent physical safeguards.
- **Maturity and support burden:** use staged rollout and block distribution
  when verification or smoke tests fail.
- **Licensing and third-party rights:** validate dependency, model, and asset
  terms and publish final commercial terms before sales.

## Decision gates

Do not launch a paid or broad-distribution offer until the selected build has
passed the checks in [RELEASE_VERIFICATION.md](RELEASE_VERIFICATION.md), the
supported-target smoke test has passed, known critical issues are resolved,
and the license, packaging, support, and customer claims are reviewed.
