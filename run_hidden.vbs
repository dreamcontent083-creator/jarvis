' JARVIS hidden start without a console window (manual use). Prefers pythonw from .venv.
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir
pyw = dir & "\.venv\Scripts\pythonw.exe"
If fso.FileExists(pyw) Then
  sh.Run """" & pyw & """ """ & dir & "\jarvis_start.pyw""", 0, False
Else
  sh.Run """" & dir & "\run_jarvis.bat"" hidden", 0, False
End If
