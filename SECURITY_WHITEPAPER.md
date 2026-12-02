# Auren Security and Privacy Notes

## Current behavior

* The default text-generation provider is Ollama at `127.0.0.1:11434`. An API key in the environment does not switch the provider.
* A hosted or other OpenAI-compatible provider is used only when `LLM_PROVIDER=openai-compatible` is explicitly set. `LLM_API_KEY` or `OPENAI_API_KEY` may then be used as credentials; `LLM_BASE_URL` can select an endpoint.
* Voice transcription uses local Whisper. The previous Google transcription fallback has been removed. Whisper weights may need to be downloaded before first use.
* SQLite memory and the local document vault are stored on disk without application-level encryption. On macOS, encryption at rest depends on the user's FileVault configuration.
* The HUD, HTTP servers, WebSocket bridges, optional hardware integrations, and model downloads have separate network behavior. This project has not undergone a complete network-traffic audit, so it should not be described as universally air-gapped or as guaranteeing that no data can leave the machine.

## Practical guidance

Do not index sensitive documents unless you understand where the configured model endpoint and local files reside. Keep `LLM_PROVIDER` unset or set to `ollama` for local inference. Do not expose HUD or bridge ports to untrusted networks.

Robotics interlocks in this code are experimental software controls. Use a separate, physical emergency stop and supervised testing; no software test suite certifies safe motor operation.
