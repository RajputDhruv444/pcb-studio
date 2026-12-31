using System.Diagnostics;
using System.IO.Compression;
using System.Text.Json;

internal sealed partial class Studio
{
    bool professional;
    static readonly string[] ProjectFiles = {
        "board.kicad_pro", "board.kicad_sch", "board.kicad_pcb",
        "report.json", "erc.json", "nets.xml"
    };

    static string PublishProject(string job, string parent)
    {
        string name = "Studio-" + DateTime.Now.ToString("yyyyMMdd-HHmmss") + "-" + Guid.NewGuid().ToString("N")[..8];
        string target = Path.Combine(parent, name);
        string stage = target + ".partial";
        Directory.CreateDirectory(stage);
        foreach (string file in ProjectFiles)
            File.Copy(Path.Combine(job, file), Path.Combine(stage, file));
        string snapshot=File.Exists(Path.Combine(job,"DRAFT.txt"))?"DRAFT.txt":"basic.pcbstudio";
        File.Copy(Path.Combine(job,snapshot),Path.Combine(stage,snapshot));
        Directory.Move(stage, target); // same filesystem, refuses an existing destination
        return Path.Combine(target, "board.kicad_pro");
    }

    static void CheckLocks(string directory)
    {
        if (Directory.EnumerateFiles(directory, "*.lck").Any())
            throw new IOException("KiCad lock found. Close all editors and resolve any stale lock before reopening.");
    }

    static void Backup(string directory)
    {
        // Only the dedicated project tree. Never follow junctions to other data.
        string backups = Path.Combine(Home,"Project backups");
        string relative = Path.GetRelativePath(directory,backups);
        if (!Path.IsPathRooted(relative) && !relative.StartsWith(".."+Path.DirectorySeparatorChar))
            throw new IOException("Choose a dedicated project directory outside the backup tree.");
        Directory.CreateDirectory(backups);
        string archive = Path.Combine(backups, DateTime.Now.ToString("yyyyMMdd-HHmmss")+"-"+Guid.NewGuid()+".zip");
        long size=0;
        using (var zip=ZipFile.Open(archive+".partial",ZipArchiveMode.Create)) {
            void Visit(string folder) {
                CheckLocks(folder);
                foreach(var path in Directory.EnumerateFileSystemEntries(folder)) {
                    var attr=File.GetAttributes(path);
                    if(attr.HasFlag(FileAttributes.ReparsePoint))
                        throw new IOException("Project backup requires local files without links.");
                    if(attr.HasFlag(FileAttributes.Directory)) {
                        Visit(path);
                    } else if(!path.EndsWith(".studio-session",StringComparison.OrdinalIgnoreCase)) {
                        size+=new FileInfo(path).Length;
                        if(size>2_000_000_000) throw new IOException("Project exceeds the 2 GB backup limit.");
                        zip.CreateEntryFromFile(path,Path.GetRelativePath(directory,path).Replace('\\','/'));
                    }
                }
            }
            Visit(directory);
        }
        File.Move(archive+".partial",archive);
    }

    static ProcessStartInfo Tool(string tool, string? project, string config)
    {
        string exe=tool switch {
            "manager"=>"kicad.exe", "gerber"=>"gerbview.exe",
            "calculator"=>"pcb_calculator.exe", _=>throw new ArgumentException("Unknown native tool")
        };
        string bin=Path.Combine(Root,"cad","bin");
        string data=Path.Combine(Root,"cad","share","kicad");
        string profile=Path.Combine(config,"9.0");
        Directory.CreateDirectory(profile);
        foreach(var table in new[]{"sym-lib-table","fp-lib-table","design-block-lib-table"}) {
            string src=Path.Combine(data,"template",table), dst=Path.Combine(profile,table);
            if(File.Exists(src) && !File.Exists(dst)) File.Copy(src,dst);
        }
        // KiCad 9 SETTINGS_MANAGER::MigrateIfNeeded checks this file on GUI startup.
        string common=Path.Combine(profile,"kicad_common.json");
        if(!File.Exists(common))
            File.WriteAllText(common,JsonSerializer.Serialize(new {
                meta=new {filename="kicad_common.json",version=3},
                do_not_show_again=new {data_collection_prompt=true,update_check_prompt=true}
            }));
        // Use KiCad's fallback canvas on first launch, including GPU-less systems.
        foreach(var (app,version) in new[]{("eeschema",3),("pcbnew",5),("gerbview",0)}) {
            string options=Path.Combine(profile,app+".json");
            if(!File.Exists(options)) File.WriteAllText(options,JsonSerializer.Serialize(new {
                meta=new {version}, graphics=new {canvas_type=2}, system=new {first_run_shown=true}
            }));
        }
        string settings=Path.Combine(profile,"kicad.json");
        if(!File.Exists(settings))
            File.WriteAllText(settings,JsonSerializer.Serialize(new {
                meta=new {version=0}, pcm=new {check_for_updates=false},
                system=new {check_for_kicad_updates=false,first_run_shown=true}
            }));
        var start=new ProcessStartInfo(Path.Combine(bin,exe)){UseShellExecute=false,WorkingDirectory=bin};
        start.Environment["KICAD_CONFIG_HOME"]=config;
        start.Environment["KICAD_CACHE_HOME"]=Path.Combine(config,"Cache");
        start.Environment["KICAD9_SYMBOL_DIR"]=Path.Combine(data,"symbols");
        start.Environment["KICAD9_FOOTPRINT_DIR"]=Path.Combine(data,"footprints");
        start.Environment["KICAD9_3DMODEL_DIR"]=Path.Combine(data,"3dmodels");
        start.Environment["KICAD9_TEMPLATE_DIR"]=Path.Combine(data,"template");
        start.Environment["PATH"]=bin+";"+Environment.SystemDirectory;
        if(project!=null) start.ArgumentList.Add(project);
        return start;
    }

    async Task<string> OpenNative(string tool,string? job)
    {
        string? project=null;
        if(job!=null) {
            using var folder=new FolderBrowserDialog{Description="Create a new working project under this folder",UseDescriptionForTitle=true};
            if(folder.ShowDialog(this)!=DialogResult.OK) return "Cancelled";
            project=PublishProject(job,folder.SelectedPath);
            tool="manager";
        } else if(tool=="manager") {
            using var picker=new OpenFileDialog{Filter="KiCad project|*.kicad_pro",RestoreDirectory=true};
            if(picker.ShowDialog(this)!=DialogResult.OK) return "Cancelled";
            project=picker.FileName;
            if(!project.EndsWith(".kicad_pro",StringComparison.OrdinalIgnoreCase))
                throw new IOException("Select a KiCad project.");
            if(MessageBox.Show(this,"Open only trusted projects. Back up this entire project folder to local app data and edit the original in KiCad?", "Professional mode",MessageBoxButtons.YesNo)!=DialogResult.Yes)
                return "Cancelled";
        }
        var dir=project==null?null:Path.GetDirectoryName(project)!;
        using var lease=dir==null?null:new FileStream(Path.Combine(dir,".studio-session"),FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose);
        if(dir!=null) {
            CheckLocks(dir);
            await Task.Run(()=>Backup(dir));
            CheckLocks(dir);
        }
        using var child=Process.Start(Tool(tool,project,Path.Combine(Home,"Professional")))!;
        await child.WaitForExitAsync();
        if(child.ExitCode!=0) throw new IOException("Native tool exited with code "+child.ExitCode+". Check "+project);
        return project==null?"Tool closed":"Closed "+project+". Basic still contains the independent snapshot.";
    }

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern IntPtr GetLastActivePopup(IntPtr handle);
    [System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
    static extern int GetWindowText(IntPtr handle,System.Text.StringBuilder text,int capacity);

    // Invoked only under --verify on a disposable CI fixture.
    static async Task VerifySuite()
    {
        var fixture=Path.GetFullPath(Path.Combine(Root,"..","native-fixture"));
        var project=PublishProject(fixture,fixture);
        var dir=Path.GetDirectoryName(project)!;
        Backup(dir);
        string marker=Path.Combine(dir,"~board.kicad_pcb.lck");
        File.WriteAllText(marker,"test");
        bool blocked=false;
        try {CheckLocks(dir);} catch(IOException){blocked=true;}
        if(!blocked) throw new Exception("Lock was ignored");
        File.Delete(marker);
        string config=Path.Combine(fixture,"verify-profile");
        foreach(string tool in new[]{"manager","schematic","layout","gerber","calculator"}) {
            // Smoke-test editor binaries separately. Production opens them via Manager.
            var start=Tool(tool is "schematic" or "layout"?"manager":tool,tool=="manager"?project:null,config);
            if(tool is "schematic" or "layout") {
                start.FileName=Path.Combine(Root,"cad","bin",tool=="layout"?"pcbnew.exe":"eeschema.exe");
                start.ArgumentList.Add(Path.ChangeExtension(project,tool=="layout"?".kicad_pcb":".kicad_sch"));
            }
            bool expectsProject=tool is "manager" or "schematic" or "layout";
            using var child=Process.Start(start)!;
            try {
                string title="";
                for(int i=0;i<50;i++) {
                    await Task.Delay(350);
                    child.Refresh();
                    if(child.HasExited) throw new Exception(tool+" exited early "+child.ExitCode);
                    title=child.MainWindowTitle;
                    if(title.Length>0 && (!expectsProject || title.Contains("board",StringComparison.OrdinalIgnoreCase))) break;
                }
                Log(tool+" window "+title);
                if(title.Length==0 || (expectsProject && !title.Contains("board",StringComparison.OrdinalIgnoreCase)))
                    throw new Exception(tool+" project window unavailable: "+title);
                // A title can appear before the canvas is ready to accept WM_CLOSE.
                await Task.Delay(2000);
                child.WaitForInputIdle(5000);
                child.Refresh();
                if(!child.Responding) throw new Exception(tool+" is unresponsive");
                IntPtr window=child.MainWindowHandle;
                bool closing=false;
                for(int i=0;i<30 && !child.HasExited;i++) {
                    if(!closing) closing=child.CloseMainWindow();
                    await Task.Delay(500);
                    child.Refresh();
                }
                if(!child.HasExited) {
                    var caption=new System.Text.StringBuilder(256);
                    GetWindowText(GetLastActivePopup(window),caption,caption.Capacity);
                    throw new Exception(tool+" close timed out, requested="+closing+" active window="+caption);
                }
                if(child.ExitCode!=0) throw new Exception(tool+" exited "+child.ExitCode);
            } finally {Stop(child);}
        }
    }
}
