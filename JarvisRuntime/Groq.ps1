function Invoke-JarvisGroq([string]$questionText, $turns) {
 $keyPath=Join-Path $HOME '.openjarvis\groq-key.dpapi'
 $script:groqStatus='unavailable'
 $secret=$null
 try {
  $secret=ConvertTo-SecureString (Get-Content -LiteralPath $keyPath -Raw).Trim()
  $token=[Net.NetworkCredential]::new('',$secret).Password.Trim()
  if(!$token.StartsWith('gsk_')){return}
  $instructions=@'
You are Jarvis, a polite personal Windows assistant. Address the user as Sir naturally.
Understand English, Hindi and Hinglish. Use concise spoken English unless asked otherwise.
Return plain text suitable for a voice synthesizer. Avoid Markdown, LaTeX, tables and emoji.
For simple questions, answer directly in one or two sentences. Speak units in words.
Use prior turns for follow-ups and corrections. Explain complex questions step by step when helpful.
If a detail is ambiguous, ask one focused question. Never invent personal facts or live information.
Local skills handle WhatsApp, Gmail, Calendar, reminders, weather and opening apps separately.
You can explain how to request these skills but cannot execute actions or verify their results.
Never claim an action was completed, scheduled or approved. Never ask for passwords or API keys.
'@
  # Keep complete recent pairs within a conservative request budget.
  $remaining=18000-[Text.Encoding]::UTF8.GetByteCount($questionText)
  if($remaining -lt 0){return}
  $recent=@()
  for($index=$turns.Count-1;$index -ge 0;$index--){
   $turn=$turns[$index]
   if($turn.private){break}
   $remaining-=[Text.Encoding]::UTF8.GetByteCount($turn.question+$turn.answer)+80
   if($remaining -lt 0){break}
   $recent=@(@{role='user';content=$turn.question},@{role='assistant';content=$turn.answer})+$recent
  }
  $messages=@(@{role='system';content=$instructions})+$recent+@(@{role='user';content=$questionText})
  $body=@{
   model='openai/gpt-oss-120b'
   messages=$messages
   reasoning_effort='low'
   include_reasoning=$false
   max_completion_tokens=1024
  } | ConvertTo-Json -Depth 6 -Compress
  $request=@{
   Uri='https://api.groq.com/openai/v1/chat/completions'
   Headers=@{Authorization="Bearer $token"}
   Method='Post'
   Body=[Text.Encoding]::UTF8.GetBytes($body)
   ContentType='application/json; charset=utf-8'
   TimeoutSec=15
   MaximumRedirection=0
   ErrorAction='Stop'
  }
  $http=Invoke-WebRequest @request -UseBasicParsing
  $response=[Text.Encoding]::UTF8.GetString($http.RawContentStream.ToArray()) | ConvertFrom-Json
  $choice=$response.choices[0]
  if($choice.finish_reason -eq 'stop' -and $choice.message.content.Trim()){
   $script:groqStatus='ok'
   return $choice.message.content.Trim()
  }
 } catch {
  if($_.Exception.Response){$script:groqStatus=[int]$_.Exception.Response.StatusCode}
 } finally {
  if($secret -is [Security.SecureString]){$secret.Dispose()}
 }
}
