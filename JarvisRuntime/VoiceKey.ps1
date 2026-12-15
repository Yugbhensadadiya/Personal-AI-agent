Add-Type -AssemblyName System.Windows.Forms
$f=New-Object Windows.Forms.Form
$f.Text='Jarvis - ElevenLabs'
$f.Width=460
$f.Height=170
$f.StartPosition='CenterScreen'
$l=New-Object Windows.Forms.Label
$l.Text='Paste your NEW ElevenLabs key here. It will be encrypted.'
$l.SetBounds(15,15,420,25)
$t=New-Object Windows.Forms.TextBox
$t.UseSystemPasswordChar=$true
$t.SetBounds(15,45,405,25)
$b=New-Object Windows.Forms.Button
$b.Text='Save securely'
$b.SetBounds(140,80,150,30)
$b.Add_Click({
 if($t.Text.Trim() -match "^[a-fA-F0-9]{64}$" -or $t.Text.Trim().Length -lt 16){$t.Clear(); [void][Windows.Forms.MessageBox]::Show($f,"This looks like an ID or an incomplete key. Paste the secret shown when you create a key."); return}
 $secret=ConvertTo-SecureString $t.Text.Trim() -AsPlainText -Force
 $t.Clear()
 $path=Join-Path $HOME '.openjarvis\elevenlabs.dpapi'
 $secret | ConvertFrom-SecureString | Set-Content -LiteralPath $path -ErrorAction Stop
 [void][Windows.Forms.MessageBox]::Show($f,"Saved securely. Return to the chat for testing."); $f.Close()
})
$f.Controls.AddRange(@($l,$t,$b))
$f.TopMost=$true
[void]$f.ShowDialog()

