function Invoke-JarvisSkill([string]$mode,[string]$value){
 $input64=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($value))
 $input64 | & "$PSScriptRoot\env\Scripts\python.exe" "$PSScriptRoot\assistant_skills.py" $mode | ConvertFrom-Json
}
function Confirm-JarvisSend([string]$reply){
 return ($reply.Trim() -match '^(?:(?:yes|please|okay|ok)[, ]+)?send\s+it(?:,?\s+please)?[.!]?$')
}
function Ask-JarvisFollowup([string]$prompt,[switch]$Once){
 if($WebMode){
  Send-JarvisEvent 'prompt' $prompt
  return Read-JarvisInput
 }
 Write-Host $prompt
 if(!$script:spoken){return Read-Host 'You'}
 Add-Type -AssemblyName System.Speech
 $v=New-Object System.Speech.Synthesis.SpeechSynthesizer
 try{$v.Speak($prompt)}finally{$v.Dispose()}
 $heard=& "$PSScriptRoot\Listen.ps1"
 if(!$heard -and !$Once){Write-Host 'I missed that. Please try once more after the beep.'; $heard=& "$PSScriptRoot\Listen.ps1"}
 return $heard
}
function Invoke-JarvisLocal([string]$request,[switch]$MessageDraft){
 if(!$MessageDraft){
  $r=Invoke-JarvisSkill 'ask' $request
  if($r.answer){return $r.answer}
  return 'No action taken.'
 }
 $r=Invoke-JarvisSkill 'draft' $request
 if($r.answer){return $r.answer}
 if(!$r.jid){return 'No action taken.'}
 $kind=if($r.jid.EndsWith('@g.us')){'group'}elseif($r.unverified){'unverified chat display name'}else{'contact'}
 $suffix=if($r.jid.EndsWith('@s.whatsapp.net')){' ending in '+($r.jid.Split('@')[0] -replace '^.*(....)$','$1')}else{''}
 if($r.unverified -or $r.partial){
  $confirmed=$false
  foreach($attempt in 1,2){
   $ok=Ask-JarvisFollowup "I found WhatsApp $kind, $($r.name)$suffix. Is that the right chat? Say yes or cancel."
   if(!$ok -or $ok -match '\b(no|cancel|stop|wrong)\b'){break}
   if(($ok -replace '[^a-zA-Z ]','').Trim() -match '^(yes|yes please|correct|yes that is correct|yes thats correct|yes sir|yes its correct)$'){$confirmed=$true;break}
   Write-Host 'I could not confirm the name.'
  }
  if(!$confirmed){return 'Cancelled. Nothing was sent.'}
 }
 if(!$r.text){
  $body=Ask-JarvisFollowup "What should I say to $($r.name)?"
  if(!$body -or !$body.Trim() -or $body.Trim() -match '^(cancel|stop|never mind|no)[.!]?$'){return 'Cancelled. Nothing was sent.'}
  if($body.Trim() -match '^(?:please\s+)?(?:send\s+(?:(?:a|the)\s+)?(?:whats\s?app\s+)?(?:m-+)?(?:message|text)\s+to|message|text)\s+'){
   $again=Invoke-JarvisSkill 'draft' $body.Trim()
   if(!$again.jid -or $again.jid -ne $r.jid -or !$again.text){return 'I could not confirm the same contact and message. Please start again. Nothing sent.'}
   $body=$again.text
  }
  $r.text=$body.Trim()
 }
 if($r.text.Length -gt 500){return 'Please keep the message under 500 characters. Nothing sent.'}
 $confirmation=Ask-JarvisFollowup "To $($r.name) on WhatsApp. Message: $($r.text) Shall I send it? Say Send it or No." -Once
 if(!$confirmation -or !(Confirm-JarvisSend $confirmation)){return 'Cancelled. Nothing was sent.'}
 return (Invoke-JarvisSkill 'approved' ($r|ConvertTo-Json -Compress)).answer
}

function Get-MessageIntent([string]$q){
 $line=$q.Trim() -replace '^(?:(?:now|uh+|um+|okay|ok|so|hi|hey|hello|jarvis|please|i want you to|i want to|i would like to|can you|could you|would you|will you|you have to)[ ,:]+)+',''
 if($line -match '^(?:have you sent|did you send|was (?:it|the message) sent|has (?:it|the message) been sent|is it sent|message delivery status)\b'){return 'status'}
 if($line -match '^(?:send|i approve|send (?:it|now|\d+|(?:the |a )?message)|yes,? send it)[ .!?]*$' -or $line -match '^i approve[., ]+send\b'){return 'orphan'}
 if($line -match '^(?:message (?!from\b|status\b)|text |tell (?!me\b)|send (?!.*\b(?:email|gmail)\s+to\b)|whats ?app .+ (?:that|saying) |i have .+ named (?:person|contact) (?:in|on) whats ?app.*\bsend\b)'){return 'draft'}
}
