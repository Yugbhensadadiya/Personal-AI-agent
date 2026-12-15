# Regression plan

Run the [offline entry point](../../JarvisRuntime/tests/README.md) twice. Compare the results map by case name against [the recorded map](outcomes.json). Investigate added or missing checks, unexpected passes and any change of verdict. Keep runner errors distinct from product failures. Never substitute a live account for a missing fixture.

| Area | Exercise and expected evidence |
|---|---|
| A | Validate launcher and temporary endpoint, controller idle, mock wake, window show/close, reset and matching ID restore. Reject different ID recovery |
| B | Mock HTTP success, error, timeout, 429, malformed and empty replies. Verify Groq history, private bypass and Qwen fallback with output budgets |
| C | Share injected speech and typing, inspect checkpoint, reject corrupt facts, retrieve one and 30 notes, reject overflow at 30 and length 251. Verify 64 turns and 128 entries |
| D | Resolve exact and alias, reject ambiguity, unknown and changed recipients. Require preview, explicit send, reject cancellations and stale or interrupted prompts. Check synthetic unread totals and removal. Node covers duplicate self-events only |
| E | Test read-only route guards, mock Google clients for Gmail counts, Calendar formatting, Drive names, missing input, expired credentials and timeouts |
| F | Parse relative, absolute and invalid time. Claim a protected synthetic alert once, simulate interrupted delivery and expect retry. Mock briefing and service failures. Cancellation unsupported |
| G | Resolve desktop and website aliases, intercept launch, weather, search and file picker, reject unknown target. Use temporary document |
| H | Invoke real HTTP handler in memory with fake headers, body and connection. Check grant, bearer, origin, JSON, size, invalid action, conflict, changed revision, reconnect snapshot, voice preference and long poll wake |
| I | Round-trip synthetic DPAPI data and reject corruption. Require permission checks, private model routing and output filtering. Disable network and OS actions in Python regression child |
| J | Simulate worker startup failure, EOF, malformed response, capture exception and blocked stdout. Bound fake hang at three seconds. Other child deadlines are 65 seconds each. Validate dependency imports and malformed persisted state |

Python unittest uses injected services and temporary fixtures. PowerShell uses temporary copies with home and weather boundaries redirected, stub briefing and mocked HTTP and dispatch. Node executes the reviewed offline test branch. No browser, actual provider traffic, hardware, scheduler, real notification or end-to-end send is exercised. Missing interpreter prevents startup. Missing package checks fail or block dependent cases. Real crash recovery, missing native binaries and network reconnect timing remain manual.
