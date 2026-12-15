param([string]$Message='Hello Sir, I am ready. Shall we take a look at your day?')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$v=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object DisplayName -Match 'Ravi' | Select-Object -First 1
if(!$v){throw 'Ravi unavailable'}
$v.DisplayName
$s=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::new()
$s.Voice=$v
$op=$s.SynthesizeTextToStreamAsync($Message)
$m=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1} | Select-Object -First 1
$stream=$m.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null,@($op)).GetAwaiter().GetResult()
$audio=[IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
$mem=New-Object IO.MemoryStream
$audio.CopyTo($mem)
$mem.Position=0
if(!$PSBoundParameters.ContainsKey('Message')){[IO.File]::WriteAllBytes("$PSScriptRoot\Ravi.wav",$mem.ToArray())}
$player=[System.Media.SoundPlayer]::new($mem)
$player.PlaySync()
'Playback complete'
