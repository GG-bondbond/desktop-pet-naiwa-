' 奶蛙桌面宠物 - 无窗口启动脚本
Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)

pythonPath = "C:\python\pythonw.exe"
If Not fso.FileExists(pythonPath) Then
    pythonPath = "C:\python\python.exe"
End If

WshShell.CurrentDirectory = scriptDir
WshShell.Run """" & pythonPath & """ """ & scriptDir & "\idle_pet.py""", 0, False

Set fso = Nothing
Set WshShell = Nothing
