' JARVIS hidden start: no console window, JARVIS waits in the tray and listens.
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir
sh.Run """" & dir & "\run_jarvis.bat"" hidden", 0, False
