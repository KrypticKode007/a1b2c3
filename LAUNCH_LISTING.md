# Auren developer preview

**Status: experimental source-available project; not a production or safety
certified product.**

Auren is a local-first assistant prototype for workstation experimentation.
The project combines a Python command interface, local memory and document
retrieval, configurable language-model routing, and experimental observer
tools.

## Current capabilities

- Run the assistant with a local Ollama model by default.
- Index supported local documents and inspect retrieved memories.
- Review evidence and limitations associated with the last response.
- Run the automated Python and C++ verification gate with
  `make verify-release`.

## Important limitations

- Generated responses can be inaccurate and are not independently verified.
- Local inference is the default, not a guarantee that every configuration or
  integration stays offline. Hosted-compatible providers require explicit
  configuration.
- Android builds are debug candidates and require separate device testing.
- Robotics and physical actuation are experimental. Automated tests are not
  hardware validation or a substitute for an independent emergency stop and
  supervised testing.
- This project is not represented as a medical, security, or safety product.

## Availability

There is no live paid download or purchase channel currently configured. See
[PRICING.md](PRICING.md) for licensing status and [ONBOARDING.md](ONBOARDING.md)
for the macOS workstation setup. Read [SECURITY_WHITEPAPER.md](SECURITY_WHITEPAPER.md)
before using sensitive data.
