# One hidden controller owns the microphone and the shared conversation.
$ErrorActionPreference='Stop'
$env:AURA_LOGIN_SESSION=[guid]::NewGuid().ToString('N')
while($true){
 $worker=Start-Process -FilePath "$PSScriptRoot\env\Scripts\python.exe" -WindowStyle Hidden -PassThru -WorkingDirectory $PSScriptRoot -ArgumentList 'web_server.py --background'
 $worker.WaitForExit()
 $code=$worker.ExitCode
 $worker.Dispose()
 if($code -eq 17){return}
 Start-Sleep -Seconds 3
}
