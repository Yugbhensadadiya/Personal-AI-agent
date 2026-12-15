# Aura | J.A.R.V.I.S.

A Windows voice and web assistant. One Python session coordinates the local web UI, wake detection, speech and a PowerShell command worker. The worker routes local skills and eligible cloud questions with a Qwen fallback.

This repository contains reviewed source and an offline regression suite. Personal profiles, credentials, linked sessions, legacy personalized fixtures, executables, model weights and installed packages are intentionally absent. The bundled install.ps1 targets upstream OpenJarvis and is not a one-step installer for this custom runtime.

- [Environment](docs/baseline/ENVIRONMENT_BASELINE.md)
- [Dependencies](docs/baseline/RUNTIME_DEPENDENCIES.md)
- [Testing](JarvisRuntime/tests/README.md)
- [Baseline outcomes](docs/baseline/BASELINE_TEST_REPORT.md)

Use an isolated Windows environment for testing. Review the known issues before connecting accounts. Normal startup may capture voice and send command audio to a speech provider. Never commit profile data. Git uses an explicit file allowlist, so review new files and add their paths to .gitignore before staging.
