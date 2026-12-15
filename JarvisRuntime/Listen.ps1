param([switch]$TestMic,[switch]$Sample,[switch]$WebInput)
$secret=ConvertTo-SecureString (Get-Content "$HOME\.openjarvis\elevenlabs.dpapi" -Raw).Trim()
$opts=@()
if($Sample){$opts+='--sample'}else{Write-Host 'Speak after the beep. Pause to finish (12 seconds max). Audio goes to ElevenLabs.'}
$data=[Net.NetworkCredential]::new('',$secret).Password | & "$PSScriptRoot\env\Scripts\python.exe" "$PSScriptRoot\listen_cloud.py" @opts
$result=$data | ConvertFrom-Json
if($WebInput){return $result}
if($result.offline){Write-Host 'Using local English transcription.'}
if($result.error){Write-Host $result.error; return}
if(!$result.text){Write-Host 'No speech was transcribed.'; return}
$result.text
