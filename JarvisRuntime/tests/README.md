# Offline regression suite

From the project root on Windows with the recorded dependencies in place, run

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\JarvisRuntime\Run-RegressionTests.ps1
~~~

Use only this entry point. It selects the local virtual environment and launches isolated children with temporary home directories. Existing root-level test scripts may use real services and are excluded. The Node test branch exits before pairing. Review its early exit and the PowerShell redirections before testing changed code. These guards cover the reviewed paths and do not sandbox arbitrary new programs.

Reports are timestamped JSON under tests/reports. The runner prints case names and statuses only. A failure or blocked check returns nonzero. The initial baseline has three unexpected failed assertions about note retrieval and capacity. See [test plan](../../docs/baseline/REGRESSION_TEST_PLAN.md).
