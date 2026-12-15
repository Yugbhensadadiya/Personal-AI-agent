$ErrorActionPreference='Stop'
$python=Join-Path $PSScriptRoot 'env\Scripts\python.exe'
if(!(Test-Path $python)){throw 'BLOCKED - missing runtime Python'}
& $python -IB "$PSScriptRoot\tests\run.py"
exit $LASTEXITCODE
