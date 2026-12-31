using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Diagnostics;
using System.Text;
using System.Text.Json;

internal sealed partial class Studio : Form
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
        Text = "PCB Studio   /   0.3.0";
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        WindowState=FormWindowState.Maximized;
        MinimumSize=new Size(1024,640);
        Controls.Add(new Label { Text="◈   PCB Studio\n\nOpening your local workspace…", TextAlign=ContentAlignment.MiddleCenter,
            BackColor=Color.FromArgb(13,33,48),ForeColor=Color.Aquamarine,Dock=DockStyle.Fill,Font=new Font("Segoe UI",20) });
        Controls.Add(view);
        Shown += Start;
        FormClosing += (_,e) => { if(professional && e.CloseReason==CloseReason.UserClosing){e.Cancel=true; MessageBox.Show("Finish the native session first."); return;} foreach(var p in workers.Values.ToArray()) Stop(p); };
    }

    static void Stop(Process p)
    {
        try { if(!p.HasExited)p.Kill(true); } catch(InvalidOperationException) {}
    }

    async void Start(object? sender, EventArgs args)
    {
        try {
            Log("Starting window");
            try { CoreWebView2Environment.GetAvailableBrowserVersionString(); }
            catch (WebView2RuntimeNotFoundException) {
                if(!test && MessageBox.Show("PCB Studio requires WebView2. Open Microsoft’s Evergreen Runtime download page? Install the runtime and reopen PCB Studio.", "Missing WebView2", MessageBoxButtons.YesNo)==DialogResult.Yes)
                    Process.Start(new ProcessStartInfo("https://developer.microsoft.com/microsoft-edge/webview2/"){UseShellExecute=true});
                Environment.ExitCode=1;
                Close();
                return;
            }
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
                    if(ready=="true" && workers.Count==0){
                        if(Environment.GetEnvironmentVariable("STUDIO_EXPECT_RECOVERY")=="1" &&
                           await web.ExecuteScriptAsync("document.body.innerText.includes('Recovered board')")!="true")
                            throw new Exception("Missing prior workspace after update");
                        if(Environment.GetEnvironmentVariable("STUDIO_TEST_LAUNCH")=="1") {
                            if(await web.ExecuteScriptAsync("document.body.innerText.includes('Basic / Professional')")!="true")
                                throw new Exception("Missing mode switch");
                            await VerifyDisplaySizes(web);
                            await VerifySuite();
                        }
                        Log("Verified workspace and board import");
                        Close();
                        return;
                    }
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

    static async Task VerifyDisplaySizes(CoreWebView2 web)
    {
        try {
            foreach (var (width,height,scale) in new[] {
                (1366,768,1.0), (1093,614,1.25), (1280,720,1.5), (1920,1080,1.0)
            }) {
                var size=JsonSerializer.Serialize(new { width,height,deviceScaleFactor=scale,mobile=false });
                await web.CallDevToolsProtocolMethodAsync("Emulation.setDeviceMetricsOverride",size);
                string layout=await web.ExecuteScriptAsync(@"(()=>{
                    const board=document.querySelector('section svg')?.getBoundingClientRect();
                    return [innerWidth,innerHeight,devicePixelRatio,document.body.scrollWidth,
                            board?.width||0,board?.height||0];
                })()");
                var metrics=JsonSerializer.Deserialize<double[]>(layout)!;
                if(metrics[0]!=width || metrics[1]!=height || Math.Abs(metrics[2]-scale)>0.01 ||
                   metrics[3]>width || metrics[4]<300 || metrics[5]<250)
                    throw new Exception("WebView layout check failed "+size+" observed "+layout);
            }
        } finally {
            await web.CallDevToolsProtocolMethodAsync("Emulation.clearDeviceMetricsOverride","{}");
        }
    }

    async void Message(object? sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        if(e.Source!=Origin+"index.html"){if(test)Log("Rejected origin");return;}
        if(test)Log("Verification message");
        Guid id=Guid.Empty;
        bool ownsSession=false;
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
            using var request=JsonDocument.Parse(body);
            string? action=request.RootElement.TryGetProperty("action",out var op)?op.GetString():null;
            if(professional) throw new IOException("Finish the native session first.");
            if(action is "manager" or "gerber" or "calculator" or "professional" or "esp32" or "esp32s3" or "carrier32" or "carrierS3" or "audioS3") {
                if(workers.Count!=0) throw new IOException("Wait for the active job.");
                professional=ownsSession=true;
                await Task.Yield();
                if(action is "manager" or "gerber" or "calculator") {
                    var note=await OpenNative(action,null);
                    Reply(id,JsonSerializer.Serialize(new {note}),200);
                    return;
                }
            }
            if(body=="{\"action\":\"updates\"}") {
                using var http=new System.Net.Http.HttpClient(new System.Net.Http.HttpClientHandler {
                    AllowAutoRedirect=false, UseCookies=false
                }) {Timeout=TimeSpan.FromSeconds(10), MaxResponseContentBufferSize=524288};
                http.DefaultRequestHeaders.UserAgent.ParseAdd("PCB-Studio/0.3.0");
                using var response=await http.GetAsync("https://api.github.com/repos/RajputDhruv444/pcb-studio/releases/latest");
                if(response.StatusCode==System.Net.HttpStatusCode.NotFound){
                    Reply(id,JsonSerializer.Serialize(new {message="No public stable release found."}),200);
                    return;
                }
                response.EnsureSuccessStatusCode();
                using var doc=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
                var release=doc.RootElement;
                if(release.GetProperty("draft").GetBoolean() || release.GetProperty("prerelease").GetBoolean() ||
                   !Version.TryParse(release.GetProperty("tag_name").GetString()?.TrimStart('v'),out var latest))
                    throw new Exception("Unrecognized release metadata");
                var notes=release.GetProperty("body").GetString() ?? "";
                var info=latest>new Version(0,3,0)?"New version available":"Latest stable release";
                Reply(id,JsonSerializer.Serialize(new {message=$"{info} {latest}\n{notes[..Math.Min(notes.Length,1600)]}"}),200);
                return;
            }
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
            if(action=="installLab")run.Environment["PCB_DESKTOP_LAB"]="1";
            run.Environment["PCB_ROUTER"]=Path.Combine(Root,"router","freerouting-cli.exe");
            run.Environment["FREEROUTING__USER_DATA_PATH"]=Path.Combine(Home,"Router");
            run.Environment["KICAD_CACHE_HOME"]=Path.Combine(Home,"WorkerCache");
            run.Environment["KICAD_CONFIG_HOME"]=Path.Combine(Home,"KiCad");
            run.Environment["KICAD9_DATA"]=Path.Combine(Root,"cad","share","kicad");
            foreach(var key in new[]{"footprint","symbol"})run.Environment["KICAD9_"+key.ToUpperInvariant()+"_DIR"]=Path.Combine(run.Environment["KICAD9_DATA"]!,key+"s");
            process=Process.Start(run)!;
            workers.Add(id,process);
            await process.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(action=="installLab" ? 1200 : 120));
            string result=Path.Combine(temp,"result.json");
            if(process.ExitCode!=0 || !File.Exists(result) || new FileInfo(result).Length>64000000)
                throw new Exception("Worker failed or output too large. Check the installed runtimes.");
            var data=File.ReadAllText(result);
            if(ownsSession) {
                using var check=JsonDocument.Parse(data);
                if(check.RootElement.TryGetProperty("ready",out var ready) && ready.GetBoolean()) {
                    var note=await OpenNative("manager",temp);
                    data=JsonSerializer.Serialize(new {note});
                }
            }
            if(test)Log("Verification result "+data.Length);
            Reply(id,data,200);
        }catch(Exception ex){
            Log(ex.Message);
            Reply(id,JsonSerializer.Serialize(new {error=ex.Message}),422);
        }finally{
            if(ownsSession) professional=false;
            if(process!=null){workers.Remove(id);Stop(process);process.Dispose();}
            if(temp!=null)try{Directory.Delete(temp,true);}catch(IOException ex){Log(ex.Message);}
        }
    }

    void Reply(Guid id,string result,int status){
        if(!IsDisposed && !Disposing)view.CoreWebView2.PostWebMessageAsJson(JsonSerializer.Serialize(new{id,result,status}));
    }
}
