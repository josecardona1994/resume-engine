Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = oWS.SpecialFolders("Desktop") & "\Resume Engine.lnk"
Set oLink = oWS.CreateShortcut(sLinkFile)
oLink.TargetPath = "C:\Users\t_ra_\AppData\Local\Programs\Python\Python314\pythonw.exe"
oLink.Arguments = "D:\resume-engine\app.pyw"
oLink.WorkingDirectory = "D:\resume-engine"
oLink.Description = "Resume Engine"
oLink.Save
WScript.Echo "Shortcut created on Desktop!"
