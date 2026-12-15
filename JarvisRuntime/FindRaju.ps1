$ErrorActionPreference='Stop'
$s=Get-Content "$HOME\.openjarvis\elevenlabs.dpapi" | ConvertTo-SecureString
$h=@{'xi-api-key'=[Net.NetworkCredential]::new('',$s).Password}
foreach($url in @('v2/voices?search=Raju','v1/shared-voices?search=Raju')){
try{(Invoke-RestMethod "https://api.elevenlabs.io/$url" -Headers $h).voices | Where-Object name -match 'Raju.*Natural Conversationalist' | Select-Object name,voice_id,public_owner_id,free_users_allowed,rate} catch { [int]$_.Exception.Response.StatusCode; ($_.ErrorDetails.Message|ConvertFrom-Json).detail.status }}
