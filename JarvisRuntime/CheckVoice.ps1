$ErrorActionPreference='Stop'
try {
$s=Get-Content "$HOME\.openjarvis\elevenlabs.dpapi" | ConvertTo-SecureString
$h=@{'xi-api-key'=[Net.NetworkCredential]::new('',$s).Password}
$r=Invoke-RestMethod 'https://api.elevenlabs.io/v1/voices' -Headers $h
$r.voices | Where-Object {$_.category -eq 'premade' -and $_.labels.gender -eq 'male'} | Select-Object name,voice_id,@{n='accent';e={$_.labels.accent}} | Format-Table
} catch {Write-Output "Voice list unavailable $([int]$_.Exception.Response.StatusCode)"}
