# Only framed records travel from the skill worker to the local controller.
function Send-JarvisEvent([string]$kind,[string]$text){
 $event=@{kind=$kind;text=$text;provider=$script:provider}
 if($kind -in 'prompt','reply'){
  $script:playback=$text
  $script:useWindowsVoice=$kind -eq 'prompt' -or $script:privateReply
 }
 if($kind -eq 'reply'){
  $event.context=@{turns=$history.ToArray();lastSend=$script:lastSend;awaitOpen=$script:awaitOpenTarget}
 }
 $json=ConvertTo-Json -InputObject $event -Depth 7 -Compress
 [Console]::WriteLine('JARVIS:'+[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($json)))
 [Console]::Out.Flush()
}

function Read-JarvisInput {
 while($true){
  $line=[Console]::ReadLine()
  if($null -eq $line){exit}
  $request=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($line)) | ConvertFrom-Json
  switch($request.action){
   'selfchat' {
    # WhatsApp self-chat is a read-only preview, never a local approval.
    $previousPrivate=$script:privateReply
    $previousProvider=$script:provider
    $previousTarget=$script:awaitOpenTarget
    try{
     $preview=& {
      $Quiet=$true
      $history=@()
      $script:awaitOpenTarget=$false
      Get-Reply $request.text
     }
     Send-JarvisEvent 'preview' ([string]$preview)
    }catch{Send-JarvisEvent 'preview' ''}
    finally{
     $script:privateReply=$previousPrivate
     $script:provider=$previousProvider
     $script:awaitOpenTarget=$previousTarget
    }
   }
   'restore' {
    $history.Clear()
    foreach($turn in $request.text.turns){$history.Add($turn)}
    $script:lastSend=$request.text.lastSend
    $script:awaitOpenTarget=$request.text.awaitOpen
    Send-JarvisEvent 'ready' ''
   }
   'notice' {
    $script:playback=$request.text
    $script:useWindowsVoice=$true
    Send-JarvisEvent 'ready' ''
   }
   'speak' {
    try {
     if($script:playback){
      $localVoice=$script:useWindowsVoice
      if(!$localVoice){
       $audio=& "$PSScriptRoot\Speak.ps1" -Message $script:playback
       $localVoice=($audio -join ' ') -notmatch 'Voice 1 duration'
      }
      if($localVoice){
       Send-JarvisEvent 'playing' ''
       Speak-JarvisLocalNotice $script:playback
      }
     }
     Send-JarvisEvent 'played' ''
    } catch {Send-JarvisEvent 'notice' 'Audio playback unavailable.'}
   }
   'command' {return $request.text.Trim()}
   default {Send-JarvisEvent 'notice' 'Unknown request.'}
  }
 }
}

function Start-JarvisWebSession {
 $script:spoken=$false
 while($true){
  $command=Read-JarvisInput
  try {
   $answer=Get-ConversationReply $command
   if(!$answer){throw 'Empty response'}
   Send-JarvisEvent 'reply' ([string]$answer)
  } catch {
   $script:privateReply=$true
   Send-JarvisEvent 'reply' 'The request could not be verified. Check the app before retrying an action.'
  }
 }
}
