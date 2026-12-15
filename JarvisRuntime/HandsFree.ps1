function Wait-JarvisWake([string]$TestWave){
 $params=@()
 if($TestWave){$params+=$TestWave}
 & "$PSScriptRoot\env\Scripts\python.exe" "$PSScriptRoot\wake_listener.py" @params
 if($LASTEXITCODE -ne 0){throw 'Local wake recognition unavailable.'}
 return $true
}
function Test-JarvisGoodbye([string]$text){
 return ($text.Trim() -match '^(?:ok(?:ay)?[, ]+)?good[ -]?bye[, ]+jarvis[.!?]*$')
}
function Speak-JarvisLocalNotice([string]$text){
 Add-Type -AssemblyName System.Speech
 $voice=[System.Speech.Synthesis.SpeechSynthesizer]::new()
 try{$voice.Speak($text)}finally{$voice.Dispose()}
}
