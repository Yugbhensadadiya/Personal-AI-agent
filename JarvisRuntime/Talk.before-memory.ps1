param([string]$Question)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
function Test-JarvisReady {
 try { return (Invoke-RestMethod http://127.0.0.1:18081/health -TimeoutSec 2).status -eq 'ok' } catch { return $false }
}
if(!(Test-JarvisReady)){
 Start-Process "$PSScriptRoot\cpu\llama-server.exe" -ArgumentList '-m qwen.gguf --host 127.0.0.1 --port 18081 -c 4096 -t 4 -a qwen-local' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
 for($i=0;$i -lt 25;$i++){Start-Sleep 1; if(Test-JarvisReady){break}}
 if(!(Test-JarvisReady)){throw 'Jarvis could not start.'}
}
$once=[bool]$Question
Write-Host 'Jarvis | Daniel | Spoken replies use ElevenLabs credits. Press Enter to speak, type a question or type exit to close.'
do {
 if(!$once){$Question=Read-Host 'You'}
 if($Question -eq 'exit'){break}
 if(!$Question){$Question=& .\Listen.ps1; if(!$Question){continue}; Write-Host "Heard: $Question"}
 $prompt="You are Jarvis. Answer in one short, formal, polite English sentence. Address me as Sir. If unsure, say you do not know. Never claim to perform actions. Question: $Question"
 $reply= & .\env\Scripts\jarvis.exe ask --no-stream --no-context --max-tokens 80 --json -- $prompt
 if($LASTEXITCODE){throw 'Local reply failed.'}
 $raw=$reply -join "`n"
 $obj=$raw.Substring($raw.IndexOf('{')) | ConvertFrom-Json
 $answer=$obj.content
 if(!$answer){$answer=$obj.response}
 if(!$answer){$obj.PSObject.Properties.Name; throw 'No answer found.'}
 Write-Host $answer
 & .\Speak.ps1 -Message $answer
}while(!$once)

