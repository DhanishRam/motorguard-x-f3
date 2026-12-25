Procedure RunF3(Name : String);
Var
 Base, Folder, ProjectPath, Dest : String;
 WS : IWorkspace;
 Prj : IProject;
 Job : IServerDocument;
 Log : TStringList;
Begin
 Base := ''; { Supply a disposable directory ending in a separator. }
 If Base = '' Then Exit;
 Folder := Base + 'CAD\' + Name + '\';
 ProjectPath := Folder + Name + '.PrjPcb';
 Dest := Folder + 'Project Outputs for ' + Name + '\Checks';
 Log := TStringList.Create;
 Log.Add('Start ' + Name);
 Log.SaveToFile(Base + Name + '.log');
 If DirectoryExists(Dest) Then Exit;
 ResetParameters;
 AddStringParameter('ObjectKind','Project');
 AddStringParameter('FileName',ProjectPath);
 RunProcess('WorkspaceManager:OpenObject');
 ResetParameters;
 Job := Client.OpenDocument('OUTPUTJOB', Folder + Name + '.OutJob');
 If Job = Nil Then Exit;
 Client.ShowDocument(Job);
 WS := GetWorkspace;
 Prj := WS.DM_FocusedProject;
 If Prj = Nil Then Exit;
 Log.Add(Prj.DM_ProjectFullPath);
 Log.SaveToFile(Base + Name + '.log');
 If UpperCase(Prj.DM_ProjectFullPath) <> UpperCase(ProjectPath) Then Exit;
 Prj.DM_Compile;
 Client.ShowDocument(Job);
 Log.Add('Compiled');
 Log.SaveToFile(Base + Name + '.log');
 ResetParameters;
 AddStringParameter('ObjectKind','OutputBatch');
 AddStringParameter('OutputMedium','Checks');
 AddStringParameter('OutputFilePath',Dest);
 AddStringParameter('OutputPathMedia','[Media Name]');
 AddStringParameter('ReleaseManaged','false');
 AddStringParameter('DoGenerate','True');
 AddStringParameter('PromptOverwrite','FALSE');
 AddStringParameter('OpenOutput','FALSE');
 AddStringParameter('Action','Run');
 RunProcess('WorkspaceManager:GenerateReport');
 ResetParameters;
 Log.Add('GenerateReport returned');
 Log.SaveToFile(Base + Name + '.log');
 Log.Free;
End;
Procedure CheckS1;
Begin
 RunF3('MGX-S1-F3');
End;
Procedure CheckT3;
Begin
 RunF3('MGX-T3-F3');
End;
Procedure CheckRX;
Begin
 RunF3('MGX-RX-F3');
End;
