param([switch]$TextOnly,[switch]$Test)
$ErrorActionPreference='Stop'
try{
 $s=ConvertTo-SecureString (Get-Content -Raw "$HOME\.openjarvis\google-readonly.dpapi").Trim()
 $r=[Net.NetworkCredential]::new('',$s).Password | & "$PSScriptRoot\env\Scripts\python.exe" "$PSScriptRoot\google_answer.py" Briefing | ConvertFrom-Json
 $text=$r.answer
 if(!$text){$text='Sir, please reconnect Google to restore the morning briefing.'}
}catch{$text='Sir, I could not load the morning briefing.'}
if($TextOnly){return $text}
Add-Type -AssemblyName System.Speech
$v=New-Object System.Speech.Synthesis.SpeechSynthesizer
try{$v.Speak($text)}finally{$v.Dispose()}
if($Test){"Playback complete. Calendar: $($text -match 'primary calendar'). Gmail: $($text -match 'Unread inbox messages')."}
