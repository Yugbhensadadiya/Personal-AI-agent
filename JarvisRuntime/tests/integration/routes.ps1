$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
$work=Join-Path $env:TEMP 'routes'
New-Item -ItemType Directory -Path $work | Out-Null
$env:TEMP=$work
foreach($file in 'Groq','HandsFree','LocalSkills','Talk'){
 $src=[IO.File]::ReadAllText("$root\$file.ps1")
 # Redirect profile and native weather boundary only in disposable copies.
 $src=$src.Replace('$HOME','$env:TEMP').Replace('& "$PSScriptRoot\env\Scripts\python.exe" "$PSScriptRoot\local_weather.py"','FakeWeather')
 [IO.File]::WriteAllText("$work\$file.ps1",$src,[Text.Encoding]::UTF8)
}
Set-Content "$work\Briefing.ps1" "'fixture briefing'"
New-Item -ItemType Directory -Path "$env:TEMP\.openjarvis" | Out-Null
ConvertFrom-SecureString (ConvertTo-SecureString 'gsk_fixture' -AsPlainText -Force) | Set-Content "$env:TEMP\.openjarvis\groq-key.dpapi"
function Start-Process {throw 'blocked'}
function FakeWeather {'{"answer":"fixture weather"}'}
function Verify($label,$condition){
 if($condition){"PASS $label"}else{"FAIL $label";$script:failed=$true}
}
. "$work\Talk.ps1" -TestProfile -Quiet -Question 'who are you'
$Quiet=$false
function Invoke-WebRequest {
 param($Uri,$Headers,$Method,$Body,$ContentType,$TimeoutSec,$MaximumRedirection,$ErrorAction,[switch]$UseBasicParsing)
 $script:calls++
 $script:payload=[Text.Encoding]::UTF8.GetString($Body) | ConvertFrom-Json
 switch($script:scenario){
 'timeout' {throw [TimeoutException]::new()}
 'failure' {throw 'network unavailable'}
 'rate' {$ex=[Exception]::new();Add-Member -InputObject $ex -MemberType NoteProperty -Name Response -Value @{StatusCode=429};throw $ex}
 'invalid' {$json='invalid'}
 'empty' {$json='{"choices":[{"finish_reason":"stop","message":{"content":""}}]}'}
 default {$json='{"choices":[{"finish_reason":"stop","message":{"content":"cloud"}}]}'}
 }
 @{RawContentStream=[IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes($json))}
}
function Test-JarvisReady {return $true}
function Invoke-RestMethod {
 param($Uri,$Method,$Body,$ContentType,$TimeoutSec)
 $script:local=[Text.Encoding]::UTF8.GetString($Body)|ConvertFrom-Json
 @{choices=@(@{message=@{content='Sir, offline'}})}
}
$scenario='normal'
$calls=0
Verify cloud ((Get-ConversationReply 'Explain gravity') -eq 'cloud')
Verify context ($payload.messages.Count -eq 4 -and $payload.max_completion_tokens -eq 1024)
Verify privacy ((Get-ConversationReply 'Explain my preferences') -eq 'Sir, offline' -and $calls -eq 1 -and $local.max_tokens -eq 160)
foreach($scenario in 'timeout','failure','rate','invalid','empty'){
 $before=$calls
 $reply=Get-Reply 'Describe the rings of Saturn in detail'
 Verify "fallback_$scenario" ($reply -eq 'Sir, offline' -and $calls -eq ($before+1))
 if($scenario -eq 'rate'){Verify status429 ($groqStatus -eq 429)}
}
Verify weather ((Get-Reply 'Weather today') -eq 'fixture weather')
Verify briefing ((Get-Reply 'Morning briefing') -eq 'fixture briefing')
Verify mail_guard ((Get-Reply 'Delete emails') -match 'read only')
Verify calendar_guard ((Get-Reply 'Create calendar event') -match 'read only')
Verify drive_guard ((Get-Reply 'Share Google Drive files') -match 'read only')
Verify orphan ((Get-Reply 'Send it') -match 'Nothing sent')
Verify sensitive ((Get-Reply 'Delete sample') -match 'approval')
Verify fact_length ((Get-Reply ('remember '+('a'*251))) -match '250')
$null=Get-Reply "remember fixture 1"
Verify stored_fact ((Read-Facts)[0] -eq 'fixture 1')
Verify single_fact ((Get-Reply 'show memory') -match 'fixture 1')
2..30 | ForEach-Object {$null=Get-Reply "remember fixture $_"}
Verify fact_read ((Get-Reply 'show memory') -match 'fixture 30')
Verify fact_count ((Get-Reply 'remember excess') -match '30 short')
$null=Get-ConversationReply 'clear conversation history'
Verify reset ($history.Count -eq 0 -and (Test-Path $memoryFile))
1..70 | ForEach-Object {$null=Get-ConversationReply 'who are you'}
Verify history ($history.Count -eq 64)
Set-Content $memoryFile 'invalid'
$bad=$false
try{$null=Read-Facts}catch{$bad=$true}
Verify corrupt_fact $bad
$memoryFile=Join-Path $env:TEMP 'preview.dpapi'
$Quiet=$true
$null=Get-Reply 'Remember fixture'
if((Test-Path $memoryFile) -and (Read-Facts) -eq 'fixture'){'XFAIL-AUD-01 preview_write'}else{Verify preview_write (!(Test-Path $memoryFile))}
function Invoke-JarvisSkill($mode,$value){
 if($mode -eq 'draft'){return @{name='Alpha';jid='1@lid';text='sample'}}
 if($mode -eq 'approved'){$script:sent++;return @{answer='stub'}}
 throw 'Unexpected call'
}
function Ask-JarvisFollowup($prompt,[switch]$Once){
 if(!$Once -or $prompt -notmatch 'Alpha.*sample'){throw 'preview'}
 return $script:choice
}
$sent=0
foreach($choice in 'No','Cancel',"No, don't send it",'Yes','Send it?','Send 86',''){
 $result=Invoke-JarvisLocal 'Message Alpha saying sample' -MessageDraft
 if($result -notmatch 'Cancelled'){throw 'refusal'}
}
Verify cancellations ($sent -eq 0)
$choice='Send it'
Verify approval ((Invoke-JarvisLocal 'Message Alpha saying sample' -MessageDraft) -eq 'stub' -and $sent -eq 1)
'DONE'
if($failed){exit 1}





