using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Diagnostics;
using System.Text;
using System.Text.Json;

internal sealed class Studio : Form
{
    static readonly string Root = AppContext.BaseDirectory;
    static readonly string Home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PCB Studio");
    const string Origin = "https://studio.local/";
    readonly WebView2 view = new() { Dock = DockStyle.Fill, Visible = false };
    readonly Dictionary<Guid, Process> workers = new();
    readonly bool test;
    static void Log(string text) => File.AppendAllText(Path.Combine(Home,"studio.log"), $"{DateTime.Now:u} {text}\n");

    [STAThread]
    static int Main(string[] args)
    {
        using var single = new Mutex(true, @"Local\PCBStudio-06dd057c", out var first);
        if (!first) return 2;
        Directory.CreateDirectory(Home);
        ApplicationConfiguration.Initialize();
        Application.Run(new Studio(args.Contains("--verify")));
        return Environment.ExitCode;
    }

    Studio(bool verify)
    {
        test=verify;
        Text = "PCB Studio   /   0.2.0";
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        WindowState=FormWindowState.Maximized;
        MinimumSize=new Size(1024,640);
        Controls.Add(new Label { Text="◈   PCB Studio\n\nOpening your local workspace…", TextAlign=ContentAlignment.MiddleCenter,
            BackColor=Color.FromArgb(13,33,48),ForeColor=Color.Aquamarine,Dock=DockStyle.Fill,Font=new Font("Segoe UI",20) });
        Controls.Add(view);
        Shown += Start;
        FormClosing += (_,_) => { foreach(var p in workers.Values.ToArray()) Stop(p); };
    }

    static void Stop(Process p)
    {
        try { if(!p.HasExited)p.Kill(true); } catch(InvalidOperationException) {}
    }

    async void Start(object? sender, EventArgs args)
    {
        try {
            Log("Starting window");
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Home,test?"Verification":"Profile"));
            await view.EnsureCoreWebView2Async(env);
            var web=view.CoreWebView2;
            web.SetVirtualHostNameToFolderMapping("studio.local",Path.Combine(Root,"ui"),CoreWebView2HostResourceAccessKind.DenyCors);
            web.Settings.AreDevToolsEnabled=false;
            web.Settings.AreHostObjectsAllowed=false;
            web.Settings.IsStatusBarEnabled=false;
            web.Settings.IsPasswordAutosaveEnabled=false;
            web.NewWindowRequested+=(_,e)=>e.Handled=true;
            web.PermissionRequested+=(_,e)=>e.State=CoreWebView2PermissionState.Deny;
            web.NavigationStarting+=(_,e)=>e.Cancel=e.Uri!=Origin+"index.html";
            web.DownloadStarting+=(_,e)=>{
                if(!e.DownloadOperation.Uri.StartsWith("blob:"+Origin)){e.Cancel=true;return;}
                using var save=new SaveFileDialog{FileName=Path.GetFileName(e.ResultFilePath)};
                if(test||save.ShowDialog(this)!=DialogResult.OK){e.Cancel=true;return;}
                e.ResultFilePath=save.FileName;e.Handled=true;
            };
            web.WebMessageReceived+=Message;
            var loaded=new TaskCompletionSource<bool>();
            web.NavigationCompleted+=(_,e)=>loaded.TrySetResult(e.IsSuccess);
            web.Navigate(Origin+"index.html");
            if(!await loaded.Task.WaitAsync(TimeSpan.FromSeconds(30)))throw new Exception("Could not load the local frontend");
            view.Visible=true;view.BringToFront();
            if(test) {
                for(int i=0;i<120;i++){
                    string ready=await web.ExecuteScriptAsync("!!document.querySelector('section svg') && document.body.textContent.includes('Findings') && localStorage.getItem('pcb.v1')?.includes('(kicad_pcb') === true");
                    if(ready=="true" && workers.Count==0){Log("Verified workspace and board import");Close();return;}
                    await Task.Delay(500);
                }
                string state=await web.ExecuteScriptAsync("JSON.stringify([document.readyState,location.href,document.body.innerText.slice(-400),!!window.chrome?.webview])");
                throw new Exception("Workspace verification timed out "+state);
            }
        } catch(Exception ex){
            Log(ex.ToString());Environment.ExitCode=1;
            if(!test)MessageBox.Show(ex.Message+"\nDiagnostics: "+Home,"PCB Studio");
            Close();
        }
    }

    async void Message(object? sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        if(e.Source!=Origin+"index.html"){if(test)Log("Rejected origin");return;}
        if(test)Log("Verification message");
        Guid id=Guid.Empty;
        string? temp=null;
        Process? process=null;
        try {
            using var msg=JsonDocument.Parse(e.WebMessageAsJson);
            var m=msg.RootElement;
            id=m.GetProperty("id").GetGuid();
            if(m.TryGetProperty("cancel",out _)){if(workers.TryGetValue(id,out var old))Stop(old);return;}
            string body=m.GetProperty("body").GetString()!;
            if(Encoding.UTF8.GetByteCount(body)>6000000 || workers.Count>=3 || workers.ContainsKey(id))
                throw new Exception("Busy or oversized request");
            temp=Directory.CreateTempSubdirectory("PCBStudio-").FullName;
            File.WriteAllText(Path.Combine(temp,"input.json"),body);
            string bin=Path.Combine(Root,"cad","bin");
            var run=new ProcessStartInfo(Path.Combine(bin,"python.exe")){WorkingDirectory=temp,UseShellExecute=false,CreateNoWindow=true};
            run.ArgumentList.Add("-s");run.ArgumentList.Add("-X");run.ArgumentList.Add("utf8");
            run.ArgumentList.Add(Path.Combine(Root,"worker","engine.py"));
            run.Environment.Remove("PYTHONHOME");
            run.Environment["PYTHONPATH"]=Path.Combine(Root,"worker");
            run.Environment["PATH"]=bin+";"+Environment.SystemDirectory;
            run.Environment["PCB_HOME"]=Path.Combine(Root,"worker");
            run.Environment["PCB_ROUTER"]=Path.Combine(Root,"router","freerouting-cli.exe");
            run.Environment["FREEROUTING__USER_DATA_PATH"]=Path.Combine(Home,"Router");
            run.Environment["KICAD_CONFIG_HOME"]=Path.Combine(Home,"KiCad");
            run.Environment["KICAD9_DATA"]=Path.Combine(Root,"cad","share","kicad");
            foreach(var key in new[]{"footprint","symbol"})run.Environment["KICAD9_"+key.ToUpperInvariant()+"_DIR"]=Path.Combine(run.Environment["KICAD9_DATA"]!,key+"s");
            process=Process.Start(run)!;
            workers.Add(id,process);
            await process.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(120));
            string result=Path.Combine(temp,"result.json");
            if(process.ExitCode!=0 || !File.Exists(result) || new FileInfo(result).Length>64000000)
                throw new Exception("Worker failed or output too large. Check the installed runtimes.");
            var data=File.ReadAllText(result);
            if(test)Log("Verification result "+data.Length);
            Reply(id,data,200);
        }catch(Exception ex){
            Log(ex.Message);
            Reply(id,JsonSerializer.Serialize(new {error=ex.Message}),422);
        }finally{
            if(process!=null){workers.Remove(id);Stop(process);process.Dispose();}
            if(temp!=null)try{Directory.Delete(temp,true);}catch(IOException ex){Log(ex.Message);}
        }
    }

    void Reply(Guid id,string result,int status){
        if(!IsDisposed && !Disposing)view.CoreWebView2.PostWebMessageAsJson(JsonSerializer.Serialize(new{id,result,status}));
    }
}
