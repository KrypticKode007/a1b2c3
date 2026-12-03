# Auren — current positioning

## Short pitch

Auren is an experimental, local-first assistant for people who want to explore
document workflows, persistent local memory, and small language models on a
workstation. Its default inference path uses Ollama on the local machine, and
its experimental tools expose selected memory and camera telemetry for
inspection. The project is source-available and is not yet a production-ready
or safety-certified product.

## Who it may serve

These are customer hypotheses to validate, not established market findings:

- Developers and technically capable users experimenting with local assistant
  workflows.
- Researchers exploring inspectable memory, attention, and model-routing
  prototypes.
- Robotics hobbyists who want to study software interfaces in a controlled,
  supervised test environment.

## What is concrete today

- A Python workstation assistant with a local Ollama default and SQLite-backed
  local state.
- Document ingestion and retrieval features described in the README.
- Experimental answer-evidence and camera-telemetry observers.
- Automated Python and C++ checks through `make verify-release`.

The macOS workstation is the first supported milestone described by the
project. Linux is experimental; Android output is a debug candidate. Robotics
and actuation require separate device-level and supervised hardware testing.

## Claims we do not make

Auren does not guarantee that all data remains local under every configuration,
that generated answers are correct, or that the system is secure, conscious,
self-healing, or safe for physical control. Users can explicitly configure
hosted-compatible inference; they should review provider settings and the
security documentation before using sensitive information. Software tests do
not certify hardware behavior.

## Next commercial proof points

Validate a specific customer problem, run an opt-in usability pilot, measure
reliability on supported workstation configurations, establish support costs,
and publish clear license and packaging terms before making a paid-product
claim. See [BUSINESS_OVERVIEW.md](BUSINESS_OVERVIEW.md),
[PRICING.md](PRICING.md), and [RELEASE_VERIFICATION.md](RELEASE_VERIFICATION.md).
