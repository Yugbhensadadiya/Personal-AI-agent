param([string]$Message="Hello, Sir. I am ready. How may I assist you today?")
$ErrorActionPreference='Stop'
$player=$null
$file=$null
try {
$s=Get-Content "$HOME\.openjarvis\elevenlabs.dpapi" | ConvertTo-SecureString
$h=@{'xi-api-key'=[Net.NetworkCredential]::new('',$s).Password}
$i=0
foreach($id in @('onwK4e9ZLuTAKqWW03F9')){
$i++
$body=@{text="$Message";model_id='eleven_multilingual_v2';voice_settings=@{speed=0.95;stability=0.65;similarity_boost=0.75}}|ConvertTo-Json
$file=Join-Path $env:TEMP ("jarvis-"+[guid]::NewGuid()+".mp3")
Invoke-RestMethod "https://api.elevenlabs.io/v1/text-to-speech/$id" -Method Post -Headers $h -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -OutFile $file -TimeoutSec 20
Add-Type -AssemblyName PresentationCore
$player=New-Object System.Windows.Media.MediaPlayer
$player.Open([uri]$file)
if($WebMode){Send-JarvisEvent 'playing' ''}
$player.Play()
Start-Sleep -Milliseconds 1200
if(!$player.NaturalDuration.HasTimeSpan){throw "Audio unavailable"}
$remaining=$player.NaturalDuration.TimeSpan.TotalMilliseconds-$player.Position.TotalMilliseconds
if($remaining -gt 0){Start-Sleep -Milliseconds ([int]$remaining+100)}
"Voice $i duration $($player.NaturalDuration)"
}
} catch {
$code=[int]$_.Exception.Response.StatusCode
"HTTP $code"
} finally {
 if($player){$player.Close()}
 if($file){Remove-Item -LiteralPath $file -ErrorAction SilentlyContinue}
}



