Add-Type -AssemblyName System.Windows.Forms
$box=New-Object Windows.Forms.Form
$box.TopMost=$true
$ok=[Windows.Forms.MessageBox]::Show($box,'Click OK. After the beep, speak in English, Hindi or Hinglish. Jarvis will send 12 seconds of audio to ElevenLabs. Try: Hello Jarvis, can you hear me?','Jarvis live microphone test','OKCancel')
if($ok -eq 'OK'){
 $q=& "$PSScriptRoot\Listen.ps1"
 if($q){Write-Host "Heard: $q"; & "$PSScriptRoot\Talk.ps1" -Question $q}
}
