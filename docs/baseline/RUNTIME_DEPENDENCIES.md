# Dependency recovery

[Python snapshot](../../requirements-baseline.txt) lists 72 installed distributions by version. This is an inventory including transitive packages and unrelated OpenJarvis tooling. The separate upstream checkout and its development dependencies are unnecessary for the custom entry point. Package availability and a clean installation were not tested.

| Capability | Direct packages or native assets |
|---|---|
| Audio | sounddevice 0.5.6, numpy 2.4.6, vosk 0.3.45, httpx 0.28.1 and Python 3.11 audioop |
| Google | google-auth 2.63.4, google-auth-oauthlib 1.5.0, requests 2.34.2 |
| Skills | dateparser 1.5.1, ddgs 9.16.1, pypdf 7.3.1, python-docx 1.2.0 |
| Node | [Installed top-level layout](node-installed.txt), [lockfile](../../JarvisRuntime/WhatsApp/package-lock.json). Baileys 7.2.0, qrcode-terminal, pino. TypeScript is a development dependency. Use bridge.mjs through pair.py. The npm start target points at missing dist output |
| Native models | [Checksums](assets.sha256) of retained files relative to JarvisRuntime except cpu/llama-server.exe. Recover qwen.gguf (Qwen 2.5 1.5B Instruct, GGUF type 15), cpu.zip including companion DLLs, vosk-india.zip and extracted vosk-model-small-en-in-0.4. Exact native build identifier unverified |

In a disposable Windows checkout create env with Python 3.11.9 x64. Use the pinned versions of the direct packages above with compatible transitive versions from the snapshot. For closer parity review the entire snapshot and source availability first. Run npm ci in JarvisRuntime/WhatsApp against the preserved lock in a controlled restore. Verify downloaded archives and binaries before use. No install or upgrade was performed in Phase 1.2.

Talk.ps1 invokes cpu/llama-server.exe with -m qwen.gguf --host 127.0.0.1 --port 18081 -c 8192 -np 1 -t 4 -a qwen-local. Groq selects openai/gpt-oss-120b. Scribe v2 and Daniel use ElevenLabs. Neither service is needed for offline tests.
