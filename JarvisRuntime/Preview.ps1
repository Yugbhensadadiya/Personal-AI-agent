$ErrorActionPreference='Stop'
try {
$s=Get-Content "$HOME\.openjarvis\elevenlabs.dpapi" | ConvertTo-SecureString
$h=@{'xi-api-key'=[Net.NetworkCredential]::new('',$s).Password}
$i=0
foreach($id in @('JBFqnCBsd6RMkjVDRZzb','onwK4e9ZLuTAKqWW03F9','pNInz6obpgDQGcFmaJgB')){
$i++
$body=@{text="Voice $i. Hello Sir, I am ready.";model_id='eleven_multilingual_v2'}|ConvertTo-Json
$file="$PSScriptRoot\voice$i.mp3"
Invoke-RestMethod "https://api.elevenlabs.io/v1/text-to-speech/$id" -Method Post -Headers $h -ContentType 'application/json' -Body $body -OutFile $file
Add-Type -AssemblyName PresentationCore
$player=New-Object System.Windows.Media.MediaPlayer
$player.Open([uri]$file)
$player.Play()
Start-Sleep 6
"Voice $i duration $($player.NaturalDuration)"
$player.Close()
}
} catch {
$code=[int]$_.Exception.Response.StatusCode
"HTTP $code"
if($_.ErrorDetails.Message){$reason=($_.ErrorDetails.Message|ConvertFrom-Json).detail.status; if($reason -match '^[a-z_]{3,45}$'){$reason}}
}
