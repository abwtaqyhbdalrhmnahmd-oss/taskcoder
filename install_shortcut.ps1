$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$appPath = Join-Path $scriptDir 'app.py'

$pyExe = (& python -c "import sys, os; p = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe'); print(p if os.path.exists(p) else sys.executable)").Trim()

$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'TaskCoder.lnk'

$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut($lnkPath)
$lnk.TargetPath = $pyExe
$lnk.Arguments = "`"$appPath`""
$lnk.WorkingDirectory = $scriptDir
$lnk.Description = 'TaskCoder - Lightweight AI Python Task Helper'
$lnk.Save()

Write-Host "Shortcut created: $lnkPath -> $pyExe $appPath"
