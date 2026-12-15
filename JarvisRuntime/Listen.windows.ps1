param([switch]$TestMic)
Add-Type -AssemblyName System.Speech
$r=New-Object System.Speech.Recognition.SpeechRecognitionEngine([cultureinfo]'en-US')
try {
 $r.SetInputToDefaultAudioDevice()
 if($TestMic){
  $choices=New-Object System.Speech.Recognition.Choices
  $choices.Add([string[]]@('who are you','Jarvis who are you','hello Jarvis','what is your name'))
  $r.LoadGrammar([System.Speech.Recognition.Grammar]::new([System.Speech.Recognition.GrammarBuilder]::new($choices)))
 }else{$r.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))}
 $r.InitialSilenceTimeout=[timespan]::FromSeconds(12)
 $r.BabbleTimeout=[timespan]::FromSeconds(8)
 Write-Host 'Listening...'
 [System.Media.SystemSounds]::Asterisk.Play()
 $result=$r.Recognize([timespan]::FromSeconds(12))
 if($result -and $result.Confidence -ge 0.45){$result.Text}else{Write-Host 'No clear phrase detected.'}
} finally {$r.Dispose()}
