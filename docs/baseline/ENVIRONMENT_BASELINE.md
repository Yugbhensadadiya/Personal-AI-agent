# Windows runtime | 15 December 2026

Windows 11 Pro build 26300, 64-bit Python 3.11.9 at D:\Aura\JarvisRuntime\env\Scripts\python.exe, SQLite 3.45.1 supplied by Python. Windows PowerShell 5.1.26100.10248, Node 24.13.0, npm 11.6.2, Git 2.52.0.windows.1. Python and SQLite queried through the active environment. [Dependency details](RUNTIME_DEPENDENCIES.md).

Jarvis.cmd delegates to Jarvis-Web.cmd, which starts env\Scripts\pythonw.exe web_server.py --open from JarvisRuntime. Jarvis-WhatsApp.cmd is the separate pairing launcher. Aura Jarvis Login uses Background.ps1 at interactive sign-in and was Running when queried. Aura Jarvis Morning uses Briefing.ps1 at 08:00 IST and was Ready. These states do not establish recovery or delivery. Tasks remained unchanged.

The UI and authenticated API share an ephemeral IPv4 loopback port. The controller publishes a protected endpoint under the user's .openjarvis profile. Edge uses an app window and revision polling. Qwen uses 127.0.0.1 port 18081 on demand. OAuth uses a temporary loopback redirect. State includes DPAPI session, protected facts, alert files, local preferences, WhatsApp cache and separate pairing state. Keep the entire user profile outside source control.

Windows supplies USERPROFILE, SystemRoot, PATH, TEMP and TMP. The supervisor supplies AURA_LOGIN_SESSION. PowerShell module discovery uses PSModulePath, removed from worker inheritance by brain.py. No cloud secret values belong in environment manifests. Dependencies include Edge, Windows speech, WPF, WinRT location, DPAPI, Tk, microphone and audio drivers. Online features use Groq, ElevenLabs, Google APIs, WhatsApp, Open-Meteo, optional IPinfo and search providers.
