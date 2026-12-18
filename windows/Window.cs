using System;
using System.Text;
using System.IO;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Diagnostics;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;

[assembly: AssemblyTitle("CS2 City Hall")]
[assembly: AssemblyProduct("CS2 City Hall")]
[assembly: AssemblyCompany("CS2 City Hall Community")]
[assembly: AssemblyVersion("0.1.0.3")]
[assembly: AssemblyFileVersion("0.1.0.3")]

namespace CityHall {
internal static class ProcessTools {
    public static ProcessStartInfo StartInfo(string app,string args){
        string python=Path.Combine(app,"runtime","python.exe");
        return new ProcessStartInfo(python,"-B -X utf8 -u \""+Path.Combine(app,"player.py")+"\" "+args){
            CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=app,RedirectStandardOutput=true,
            RedirectStandardError=true,RedirectStandardInput=true,WindowStyle=ProcessWindowStyle.Hidden,
            StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
    }
    public static void Send(Process p,string input){
        byte[] bytes=Encoding.UTF8.GetBytes(input+"\n");
        try{p.StandardInput.BaseStream.Write(bytes,0,bytes.Length);}
        finally{Array.Clear(bytes,0,bytes.Length);p.StandardInput.Close();}
    }
    public static string Python(string app,string args,int timeout,string input=""){
        using(var p=Process.Start(StartInfo(app,args))){
            var output=p.StandardOutput.ReadToEndAsync();var errors=p.StandardError.ReadToEndAsync();
            Send(p,input);
            if(!p.WaitForExit(timeout)){p.Kill();throw new IOException("内置服务检查超时。");}
            string s=output.Result.Trim();
            if(p.ExitCode!=0)throw new IOException(s.StartsWith("ERROR ")?s.Substring(6):
                args==""?"模型检测失败，请检查连接。":"启动检查没有通过。\n"+errors.Result.Substring(0,Math.Min(errors.Result.Length,480)));
            return s;
        }
    }
    public static void Open(string file){
        try{Process.Start(new ProcessStartInfo(file){UseShellExecute=true});}
        catch{MessageBox.Show("请手动打开 "+file,"CS2 City Hall");}
    }
}
internal class BaseWindow:Form {
    protected override bool ShowWithoutActivation {get{return loc!=null&&loc.Lab;}}
    protected static Color Ink=Color.FromArgb(31,54,67), Paper=Color.FromArgb(248,245,226),
        White=Color.FromArgb(255,254,246), Gold=Color.FromArgb(255,207,97), Teal=Color.FromArgb(27,103,96),
        Muted=Color.FromArgb(74,94,102), Bad=Color.FromArgb(170,58,36);
    protected Layout loc;
    protected Label status;
    protected static Font Face(float size,bool bold=false){
        return new Font("Microsoft YaHei UI",size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Point);
    }
    protected Label TextAt(Control parent,string text,int x,int y,int w,int h,float size,Color foreground,bool bold=false){
        var l=new Label{Text=text,Location=new Point(x,y),Size=new Size(w,h),TextAlign=ContentAlignment.MiddleLeft,
            Font=Face(size,bold),ForeColor=foreground,BackColor=Color.Transparent,UseMnemonic=false};
        parent.Controls.Add(l);return l;
    }
    protected Panel Box(int y,int height){
        var p=new Panel{Location=new Point(24,y),Size=new Size(632,height),BackColor=White};
        p.Paint+=(o,e)=>{using(var line=new Pen(Color.FromArgb(199,202,183)))e.Graphics.DrawRectangle(line,0,0,p.Width-1,p.Height-1);};
        Controls.Add(p);return p;
    }
    protected Button Btn(string text,int x,int y,int w,Color bg,Action act,int h=42){
        var b=new Button{Text=text,Location=new Point(x,y),Size=new Size(w,h),BackColor=bg,
            ForeColor=bg==Teal?White:Ink,Font=Face(10,true),FlatStyle=FlatStyle.Flat,Cursor=Cursors.Hand,
            UseVisualStyleBackColor=false};
        b.FlatAppearance.BorderColor=Ink;b.FlatAppearance.BorderSize=1;
        b.Click+=(o,e)=>act();Controls.Add(b);return b;
    }
    protected void Note(string message,bool error=false){
        if(status==null||IsDisposed)return;
        status.Text=message;status.ForeColor=error?Bad:Teal;
    }
    protected void Later(Action act){
        if(!IsDisposed && IsHandleCreated)try{BeginInvoke(act);}catch(InvalidOperationException){}
    }
    protected BaseWindow(Layout p,string tag,int height){
        loc=p;
        AutoScaleDimensions=new SizeF(96,96);
        AutoScaleMode=AutoScaleMode.Dpi;
        SuspendLayout();
        Text="CS2 City Hall  ·  "+tag;
        ClientSize=new Size(680,height);BackColor=Paper;ForeColor=Ink;Font=Face(10);
        StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        var head=new Panel{BackColor=Ink,Location=new Point(0,0),Size=new Size(680,146)};
        Controls.Add(head);
        var art=new Bitmap(Assembly.GetExecutingAssembly().GetManifestResourceStream("Scene"));
        var view=new Panel{BackColor=Ink,Location=new Point(417,0),Size=new Size(263,146)};
        view.Paint+=(o,e)=>{
            e.Graphics.InterpolationMode=InterpolationMode.NearestNeighbor;
            e.Graphics.PixelOffsetMode=PixelOffsetMode.Half;
            e.Graphics.DrawImage(art,new Rectangle(0,0,view.Width,view.Height));
        };
        head.Controls.Add(view);
        TextAt(head,"CS2   /   CITY HALL     +     AIRI MAYOR",24,13,388,24,9,Gold,true);
        TextAt(head,"AI 市政厅",21,38,378,54,26,White,true);
        TextAt(head,tag+"   ·   内测版  0.1.0-3   /   Windows x64",25,100,380,26,10,Color.FromArgb(195,223,220));
    }
}
internal sealed class SetupWindow:BaseWindow {
    readonly bool remove;
    readonly Button next;
    bool working;
    Label desc;
    public SetupWindow(Layout p,bool uninstall):base(p,uninstall?"卸载与恢复":"安装向导",523){
        remove=uninstall;
        TextAt(this,remove?"卸载市政厅，恢复原有模组":"让十个部门和一位市长共同经营城市",24,160,630,40,15,Ink,true);
        var body=Box(211,162);
        string[] names=remove?new[]{"01   游戏模组","02   启动器","03   个人数据"}:new[]{"01   增强版 AIRI","02   议事大厅","03   模型连接"};
        string[] rows=remove?new[]{"移除整合版。有旧版 AIRI 备份时一并还原。","移除程序及开始菜单入口。","保留存档、攻略经验和本地设置。"}:
            new[]{"在专用实验城内建设、分区、调预算和推进时间。","旁听十局提案，查阅裁决、项目进度和实际成效。","可用自己的 DeepSeek 密钥按量付费，也可连接本地模型。"};
        for(int i=0;i<3;i++){
            TextAt(body,names[i],16,6+50*i,157,50,10,Teal,true);
            TextAt(body,rows[i],174,6+50*i,447,50,9.3f,Ink);
        }
        desc=TextAt(this,"",24,376,634,32,9.2f,Muted);
        status=TextAt(this,"",24,404,634,37,9.4f,Teal,true);
        Btn("关闭",24,456,92,White,Close);
        next=Btn(remove?"确认卸载":"安装市政厅  →",470,456,186,Gold,Go);
        if(!remove)Btn("安装位置",127,456,115,White,()=>MessageBox.Show(this,"启动器\n"+p.App+"\n\n模组\n"+p.Mod+"\n\n备份与设置\n"+p.Data,"安装位置"));
        Shown+=(o,e)=>UpdateInfo();
        FormClosing+=(o,e)=>{if(working)e.Cancel=true;};
        UpdateInfo();
        ResumeLayout(false);
    }
    void UpdateInfo(){
        if(!remove&&loc.Installed){
            desc.Text="这台电脑已经安装了整合版。可在启动器中卸载，再安装新版本。";
            next.Text="打开启动器";Note("已安装");return;
        }
        desc.Text=remove?"卸载前请退出游戏并关闭启动器。":loc.Old?
            "已发现本地 AIRI Mayor。安装时自动备份，卸载时恢复。":"仅安装到当前 Windows 账户。若订阅过同名模组，请先在游戏中禁用。";
        Note(loc.Busy?"游戏仍在运行。请保存并退出后再试，安装程序不会关闭游戏。":
            loc.Live?"请先停止市长。":remove?"不会删除城市存档。":"无需管理员权限。安装不会自动启动游戏或接管城市。",loc.Busy||loc.Live);
    }
    async void Go(){
        if(working)return;
        if(!remove&&loc.Installed){ProcessTools.Open(loc.Exe);Close();return;}
        if(loc.Busy||loc.Live){UpdateInfo();return;}
        working=true;next.Enabled=false;
        try{
            await Task.Run(()=>{
                if(remove)Deployment.Remove(loc);
                else Deployment.Install(loc,msg=>Later(()=>Note(msg)));
            });
            working=false;
            if(remove){
                MessageBox.Show(this,"已卸载。个人存档和学习记录已保留。","CS2 City Hall");
            }else{
                if(MessageBox.Show(this,"安装完成。以后从开始菜单打开 CS2 City Hall。\n\n现在打开启动器吗？游戏不会自动启动。","CS2 City Hall",MessageBoxButtons.YesNo)==DialogResult.Yes)
                    ProcessTools.Open(loc.Exe);
            }
            Close();
        }catch(Exception ex){
            working=false;next.Enabled=true;Note("操作未完成，请检查提示后重试。",true);MessageBox.Show(this,ex.Message,"CS2 City Hall");
        }
    }
}
internal sealed class LaunchWindow:BaseWindow {
    readonly ComboBox mode,model,mayorEffort,advisorEffort;
    readonly Dictionary<string,string[]> supported=new Dictionary<string,string[]>();
    static readonly string[] Levels={"off","low","high","max","same"};
    static readonly string[] Labels={"关闭","低","高","最高","跟随市长"};
    static string Code(ComboBox field){
        int i=Array.IndexOf(Labels,field.SelectedItem as string);
        return i<0?"off":Levels[i];
    }
    static void Fill(ComboBox field,string selected,string[] allowed,bool canFollow){
        field.Items.Clear();
        for(int i=0;i<Levels.Length;i++){
            if(i==0||(Levels[i]=="same"?canFollow:allowed.Contains(Levels[i])))field.Items.Add(Labels[i]);
        }
        int idx=Array.IndexOf(Levels,selected);
        field.SelectedItem=idx>=0?Labels[idx]:Labels[0];
        if(field.SelectedIndex<0)field.SelectedIndex=0;
    }
    void SelectEfforts(string mayor,string advisors){
        string[] allowed;
        if(model.SelectedIndex<0||!supported.TryGetValue(model.SelectedItem as string,out allowed))allowed=Levels;
        Fill(mayorEffort,mayor,allowed,false);
        Fill(advisorEffort,advisors,allowed,true);
    }
    readonly TextBox alias,apiKey;
    readonly NumericUpDown port,limit;
    readonly Label usage;
    readonly Control[] localFields,cloudFields;
    bool Cloud {get{return mode.SelectedIndex==2;}}
    readonly CheckBox tune;
    readonly Button find,start,stop,web,remove;
    readonly JavaScriptSerializer json=new JavaScriptSerializer();
    Process service;
    bool working,ready;
    string lastModel="", failure="";
    string Pref {get{return Path.Combine(loc.Data,"launcher.json");}}
    ComboBox Choice(Control parent,int x,int y,int w){
        var cb=new ComboBox{Location=new Point(x,y),Width=w,DropDownStyle=ComboBoxStyle.DropDownList,
            FlatStyle=FlatStyle.Standard,Font=Face(10),DropDownWidth=Math.Max(182,w)};
        parent.Controls.Add(cb);return cb;
    }
    public LaunchWindow(Layout p):base(p,"市长启动器",628){
        TextAt(this,"连接模型",24,156,250,40,14,Ink,true);
        var box=Box(201,173);
        TextAt(box,"连接方式",16,9,140,23,9,Muted,true);
        var sshTitle=TextAt(box,"SSH 别名",215,9,140,23,9,Muted,true);
        var portTitle=TextAt(box,"服务端口",410,9,130,23,9,Muted,true);
        mode=Choice(box,16,38,182);
        mode.Items.AddRange(new object[]{"本机模型","SSH 连接","DeepSeek 云端"});
        mode.SelectedIndex=0;
        alias=new TextBox{Location=new Point(215,38),Width=177,MaxLength=100,Enabled=false};
        box.Controls.Add(alias);
        port=new NumericUpDown{Location=new Point(410,38),Width=89,Minimum=1024,Maximum=65535,Value=8000};
        box.Controls.Add(port);
        find=Btn("检测模型",518,32,100,Gold,Find,37);
        box.Controls.Add(find);
        TextAt(box,"模型",16,79,175,23,9,Muted,true);
        model=Choice(box,16,108,376);
        model.DropDownWidth=450;
        tune=new CheckBox{Text="千问高强度思考",Location=new Point(410,105),Size=new Size(208,26),Font=Face(9.5f,true)};
        box.Controls.Add(tune);
        var tip=TextAt(box,"仅限支持 xhigh 的推理服务",410,134,220,25,8.4f,Muted);
        localFields=new Control[]{sshTitle,portTitle,alias,port,tune,tip};
        var keyTitle=TextAt(box,"API Key  ·  仅本次使用",215,9,182,23,9,Muted,true);
        var create=new LinkLabel{Text="获取密钥 ↗",Location=new Point(401,9),Size=new Size(98,23),
            TextAlign=ContentAlignment.MiddleRight,LinkColor=Teal,Font=Face(9,true)};
        create.LinkClicked+=(o,e)=>ProcessTools.Open("https://platform.deepseek.com/api_keys");
        box.Controls.Add(create);
        apiKey=new TextBox{Location=new Point(215,38),Width=284,MaxLength=512,
            UseSystemPasswordChar=true,AccessibleName="DeepSeek API Key"};
        box.Controls.Add(apiKey);
        var mayorTitle=TextAt(box,"市长思考",215,79,120,23,9,Muted,true);
        mayorEffort=Choice(box,215,108,123);
        mayorEffort.AccessibleName="市长思考强度";
        var advisorTitle=TextAt(box,"十局思考",355,79,139,23,9,Muted,true);
        advisorEffort=Choice(box,355,108,144);
        advisorEffort.AccessibleName="十局思考强度";
        SelectEfforts("high","off");
        var capTitle=TextAt(box,"上限（次）",518,79,100,23,9,Muted,true);
        limit=new NumericUpDown{Location=new Point(518,108),Width=100,Minimum=1,Maximum=10000,Value=100,
            AccessibleName="本次云端请求上限"};
        box.Controls.Add(limit);
        var costs=TextAt(box,"思考强度越高，等待时间和费用可能越多。市长与十局共用请求上限，费用按用量计算。",16,138,600,26,8.7f,Bad);
        usage=TextAt(this,"",227,156,310,40,10,Teal,true);
        cloudFields=new Control[]{apiKey,keyTitle,create,capTitle,limit,mayorTitle,mayorEffort,advisorTitle,advisorEffort,costs,usage};
        TextAt(this,"进入实验城",24,383,200,38,14,Ink,true);
        var how=Box(427,77);
        TextAt(how,"AIRI-Council",16,7,152,60,12,Teal,true);
        TextAt(how,"在游戏里新建或载入这个名字的城市，先手动存档。\n再点「启动市长」。关闭网页不会停止市长。",172,5,454,64,9.5f,Ink);
        status=TextAt(this,"",24,507,632,50,9.5f,Teal,true);
        start=Btn("启动市长  →",506,562,150,Gold,Play);
        stop=Btn("停止市长",506,562,150,Color.FromArgb(255,181,153),Stop);
        web=Btn("打开市政厅",370,562,124,Teal,()=>ProcessTools.Open("http://127.0.0.1:18739/"));
        Btn("离线演示",24,562,102,White,()=>ProcessTools.Open(Path.Combine(p.App,"demo.html")));
        Btn("启动游戏",136,562,102,White,()=>ProcessTools.Open("steam://rungameid/949230"));
        Btn("指南",248,562,75,White,()=>ProcessTools.Open(Path.Combine(p.App,"开始使用.txt")));
        remove=Btn("卸载与还原",542,156,114,White,()=>{
            if(!working&&service==null)Program.StartRemoval();
        },34);
        mode.SelectedIndexChanged+=(o,e)=>{
            apiKey.Clear();apiKey.ClearUndo();usage.Text="";
            if(!Cloud)port.Value=mode.SelectedIndex==1?11439:8000;
            Reset();
        };
        apiKey.TextChanged+=(o,e)=>Reset();
        limit.ValueChanged+=(o,e)=>Options();
        alias.TextChanged+=(o,e)=>Reset();port.ValueChanged+=(o,e)=>Reset();
        model.SelectedIndexChanged+=(o,e)=>{
            if(Cloud&&model.SelectedIndex>=0)SelectEfforts(Code(mayorEffort),Code(advisorEffort));
            Options();
        };
        FormClosing+=(o,e)=>{
            if(service!=null){
                if(MessageBox.Show(this,"关闭启动器会停止市长。游戏会保持打开。","退出市政厅",MessageBoxButtons.OKCancel)!=DialogResult.OK){e.Cancel=true;return;}
                Stop();
            }
        };
        LoadSettings();
        Reset();
        ResumeLayout(false);
    }
    void LoadSettings(){
        try{
            if(!File.Exists(Pref))return;
            var d=json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Pref));
            var a=d["alias"] as string;
            mode.SelectedIndex=d.ContainsKey("provider")&&d["provider"] as string=="deepseek"?2:String.IsNullOrEmpty(a)?0:1;
            alias.Text=a;port.Value=Convert.ToInt32(d["port"]);tune.Checked=(bool)d["tuning"];
            lastModel=d["model"] as string;
            SelectEfforts(d.ContainsKey("mayorEffort")?d["mayorEffort"] as string:Cloud?"off":"high",
                          d.ContainsKey("advisorEffort")?d["advisorEffort"] as string:"off");
            if(d.ContainsKey("limit"))limit.Value=Convert.ToInt32(d["limit"]);
        }catch{Note("请重新选择模型。");}
    }
    void Reset(){
        model.Items.Clear();Options();Note(Cloud?"填写自己的 DeepSeek API Key 后点「检测模型」。只读取模型列表，不发送游戏数据。":
            mode.SelectedIndex==0?"没有本地模型？在连接方式中选「DeepSeek 云端」，或点击「离线演示」。":"使用 Windows 已配置且可免密登录的 SSH 别名。端口填写服务器上的模型端口。");
    }
    void Options(){
        bool idle=!working&&service==null;
        foreach(Control c in localFields)c.Visible=!Cloud;
        foreach(Control c in cloudFields)c.Visible=Cloud;
        model.Width=Cloud?mode.Width:alias.Right-model.Left;
        apiKey.Enabled=limit.Enabled=mayorEffort.Enabled=advisorEffort.Enabled=idle;
        if(Cloud&&idle)usage.Text="云端按量付费  ·  上限 "+limit.Value+" 次";
        mode.Enabled=port.Enabled=find.Enabled=tune.Enabled=remove.Enabled=idle;
        alias.Enabled=idle&&mode.SelectedIndex==1;
        model.Enabled=idle&&model.Items.Count>0;
        start.Visible=service==null;stop.Visible=service!=null;
        start.Enabled=idle&&model.SelectedIndex>=0;
        web.Enabled=ready;
    }
    string Preferences(){
        return json.Serialize(new{provider=Cloud?"deepseek":"local",alias=mode.SelectedIndex==1?alias.Text.Trim():"",
            port=(int)port.Value,model=model.SelectedItem as string,tuning=!Cloud&&tune.Checked,limit=(int)limit.Value,
            mayorEffort=Code(mayorEffort),advisorEffort=Code(advisorEffort)});
    }
    string Query(string action){
        if(action!="list"&&action!="play")throw new ArgumentException();
        var fields=json.Deserialize<Dictionary<string,object>>(Preferences());
        fields.Add("action",action);
        fields.Add("city","AIRI-Council");
        fields.Add("parent",Process.GetCurrentProcess().Id);
        if(Cloud)fields.Add("key",apiKey.Text.Trim());
        return json.Serialize(fields);
    }
    internal void VerifyCloud(){
        if(!loc.Lab)throw new InvalidOperationException();
        mode.SelectedIndex=2;
        string marker=Guid.NewGuid().ToString("N");
        apiKey.Text=marker;
        model.Items.Add("deepseek-flash");model.SelectedIndex=0;
        if(!apiKey.UseSystemPasswordChar||Preferences().Contains(marker)||!Query("list").Contains(marker)
            ||!Query("play").Contains(marker)||!start.Enabled)throw new IOException("cloud config");
        if(Code(mayorEffort)!="high"||Code(advisorEffort)!="off")throw new IOException("initial effort");
        foreach(string level in Levels.Take(4)){
            SelectEfforts(level,"same");
            var cfg=json.Deserialize<Dictionary<string,object>>(Query("play"));
            if((string)cfg["mayorEffort"]!=level||(string)cfg["advisorEffort"]!="same")throw new IOException("effort mapping");
        }
        supported["deepseek-flash"]=new[]{"low","high"};
        SelectEfforts("max","low");
        if(mayorEffort.Items.Contains("最高")||Code(mayorEffort)!="off")throw new IOException("model levels");
        supported.Clear();
        SelectEfforts("max","low");
        File.WriteAllText(Pref,Preferences());
        using(var reopened=new LaunchWindow(loc)){
            if(!reopened.Cloud||reopened.apiKey.Text!=""||Code(reopened.mayorEffort)!="max"
                ||Code(reopened.advisorEffort)!="low")throw new IOException("settings reload");
        }
        mode.SelectedIndex=0;
        if(Query("play").Contains(marker)||apiKey.Text!=""||start.Enabled)throw new IOException("cloud reset");
        mode.SelectedIndex=2;
        apiKey.Text=marker;
        SelectEfforts("high","off");
        model.Items.Add("deepseek-flash");model.SelectedIndex=0;
        Options();Note("已读取 DeepSeek 模型列表。启动市长后，市长和十局将共用本次请求上限。");
    }
    async void Find(){
        if(Cloud&&String.IsNullOrWhiteSpace(apiKey.Text)){Note("请填写自己的 DeepSeek API Key。",true);return;}
        if(mode.SelectedIndex==1&&alias.Text.Trim()==""){Note("请填写已在 Windows 上配置的 SSH 别名。",true);return;}
        string body=Query("list");
        working=true;model.Items.Clear();Options();Note("正在读取模型列表，不发送对话或游戏数据…");
        try{
            var raw=await Task.Run(()=>ProcessTools.Python(loc.App,"",24000,body));
            supported.Clear();
            foreach(var line in raw.Split('\n')){
                if(line.StartsWith("MODEL "))model.Items.Add(line.Substring(6).TrimEnd('\r'));
                if(Cloud&&line.StartsWith("LEVELS ")){
                    string[] fields=line.Substring(7).Trim().Split(' ');
                    supported[fields[0]]=fields.Length==2?fields[1].Split(','):new string[0];
                }
            }
            if(model.Items.Count==0)throw new IOException("模型列表为空。请检查模型服务。");
            int idx=model.Items.IndexOf(lastModel);
            model.SelectedIndex=idx>=0?idx:0;
            Note(Cloud?"已读取 DeepSeek 模型列表。启动市长后，市长和十局将共用本次请求上限。":
                "找到 "+model.Items.Count+" 个模型。请选择支持工具调用、流式响应和 JSON 的模型。");
        }catch(Exception e){Note(e.Message,true);}
        finally{working=false;Options();}
    }
    void Play(){
        if(working||service!=null||model.SelectedIndex<0)return;
        if(loc.Live){Note("已有市长运行，请先关闭另一个会话。",true);return;}
        if(!loc.Busy){Note("请先打开游戏，进入 AIRI-Council 测试城并保存。",true);return;}
        string warning="市长将持续建设、分区和推进时间。请单独保存 AIRI-Council，避免同名存档。";
        if(Cloud)warning+="\n\n将向 DeepSeek 发送游戏读数、任务、对话和工具回执。模型为 "+model.Text+"，市长和十个部门都按用量计费。"
            +"\n市长思考「"+mayorEffort.Text+"」    十局思考「"+advisorEffort.Text+"」\n开启思考可能增加等待时间和费用。"
            +"\n\n本次最多 "+limit.Value+" 次模型请求，含补发。一次会议可能超过十次请求。此上限不限制费用金额。"
            +"\n\n请在启动器点「停止市长」。关闭网页不会停止，已发出的请求仍可能计费。确认使用自己的账户启动吗？";
        else warning+="\n\n请确认所选服务不会意外产生费用。";
        if(MessageBox.Show(this,warning,Cloud?"确认使用 DeepSeek 付费服务":"启动前确认",MessageBoxButtons.OKCancel,MessageBoxIcon.Information,MessageBoxDefaultButton.Button2)!=DialogResult.OK)return;
        try{
            Deployment.Check(loc.Mod,loc.Identity());
            var cfg=Query("play");
            Directory.CreateDirectory(loc.Data);
            File.WriteAllText(Pref,Preferences());
            failure="";ready=false;
            var proc=new Process{StartInfo=ProcessTools.StartInfo(loc.App,""),EnableRaisingEvents=true};
            proc.OutputDataReceived+=(o,e)=>{
                string line=e.Data;if(line==null)return;
                Later(()=>{
                    if(service!=proc)return;
                    if(line.StartsWith("USAGE ")){
                        usage.Text="已请求  "+line.Substring(6)+" 次  ·  按用量计费";
                    }else if(line.StartsWith("READY ")){
                        ready=true;Options();Note("网页已就绪，等待游戏内的 AIRI 市长发来首个请求。");
                        ProcessTools.Open("http://127.0.0.1:18739/");
                    }else if(line.StartsWith("GAME ")){
                        Note("游戏已接入。市长已发出模型请求，首次推进城市时将召开会议。");
                    }else if(line.StartsWith("WAIT ")){
                        Note("仍在等待游戏。请确认城市名为 AIRI-Council，且游戏内只加载了一份整合版 AIRI。",true);
                    }else if(line.StartsWith("ROUND ")){
                        Note("游戏已接入。第 "+line.Substring(6)+" 轮会议已召开，可到市政厅查看提案与裁决。");
                    }else if(line.StartsWith("Request stopped ")){
                        Note("有请求未完成。请检查模型工具调用、推理参数和连接状态。",true);
                    }else if(line.StartsWith("ERROR ")){failure=line.Substring(6);Note(failure,true);}
                    else if(line.StartsWith("STOPPED ")){ready=false;Options();Note(failure!=""?failure:"已停止接管。正在结束剩余的推理请求。",failure!="");}
                });
            };
            proc.ErrorDataReceived+=(o,e)=>{};
            proc.Exited+=(o,e)=>{proc.WaitForExit();Later(()=>{
                if(service!=proc)return;
                if(failure==""&&proc.ExitCode!=0)failure="服务未能启动。请重新检测模型并查看端口状态。";
                service=null;ready=false;
                if(Cloud){apiKey.Clear();apiKey.ClearUndo();}
                Options();
                Note(failure!=""?failure:"市长已停止，已完成的城市操作不会回滚。",failure!="");
                proc.Dispose();
            });};
            proc.Start();service=proc;
            proc.BeginOutputReadLine();proc.BeginErrorReadLine();
            ProcessTools.Send(proc,cfg);Options();Note("正在连接模型并启动市政厅…");
        }catch(Exception e){if(service!=null)Stop();Options();Note(e.Message,true);}
    }
    void Stop(){
        if(service==null)return;
        Directory.CreateDirectory(loc.Data);
        File.WriteAllText(Path.Combine(loc.Data,"cancel-"+service.Id),"cancel");
        File.WriteAllText(loc.Stop,"stop");
        ready=false;Options();Note("已请求停止，不会关闭游戏。");
    }
}
internal static class Program {
    static string CloneRemoval(){
        string dir=Path.Combine(Path.GetTempPath(),"CS2CityHall-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        var exe=Path.Combine(dir,"Remove.exe");
        File.Copy(Application.ExecutablePath,exe);
        return exe;
    }
    public static void StartRemoval(){
        string temp=CloneRemoval();
        Process.Start(new ProcessStartInfo(temp,"--uninstall "+Process.GetCurrentProcess().Id){UseShellExecute=true,WorkingDirectory=Path.GetDirectoryName(temp)});
        Application.Exit();
    }
    static void Render(Form form,string file){
        using(form){
            form.StartPosition=FormStartPosition.Manual;
            form.Location=new Point(-20000,-20000);
            form.ShowInTaskbar=false;
            form.Opacity=0;
            form.Show();
            Application.DoEvents();
            form.PerformLayout();
            using(var image=new Bitmap(form.Width,form.Height)){
                form.DrawToBitmap(image,new Rectangle(0,0,image.Width,image.Height));
                image.Save(file,System.Drawing.Imaging.ImageFormat.Png);
            }
        }
    }
    static void Assert(bool value,string msg){
        if(!value)throw new InvalidOperationException(msg);
    }
    static int Verify(){
        string root=Path.Combine(Path.GetTempPath(),"Council-QA-"+Guid.NewGuid().ToString("N"));
        var p=new Layout(root);
        try{
            Directory.CreateDirectory(p.Mod);
            Console.WriteLine("ROOT "+root);
            Directory.CreateDirectory(Path.Combine(p.Game,"Saves"));
            string save=Path.Combine(p.Game,@"Saves\test.cok");
            string prev=Path.Combine(p.Mod,"airimayor.dll");
            File.WriteAllText(save,"keep"); File.WriteAllText(prev,"previous");
            Render(new SetupWindow(p,false),Path.Combine(root,"setup.png"));
            try{Deployment.Install(p,s=>{},true);throw new InvalidOperationException("missing recovery");}
            catch(IOException e){if(e.Message!="LAB_ROLLBACK")throw;}
            Assert(File.ReadAllText(prev)=="previous"&&!p.Installed,"rollback");
            Console.WriteLine("PASS injected failure and rollback");
            Deployment.Install(p,s=>{});
            Assert(p.Installed&&File.ReadAllText(Path.Combine(p.Restore,"airimayor.dll"))=="previous","backup");
            Deployment.Check(p.Mod,p.Identity());Deployment.Check(p.App,p.Identity());
            Assert(File.Exists(p.Shortcut),"shortcut");
            Assert(!Directory.Exists(Path.Combine(p.App,".git"))&&File.Exists(Path.Combine(p.App,"demo.html")),"app");
            Console.WriteLine("PASS upgrade from existing AIRI, manifests, shortcut");
            Render(new LaunchWindow(p),Path.Combine(root,"launch.png"));
            var cloud=new LaunchWindow(p);
            cloud.VerifyCloud();
            Render(cloud,Path.Combine(root,"cloud.png"));
            Console.WriteLine("PASS credentials, cloud screen, provider reset, effort levels and saved preferences");
            Render(new SetupWindow(p,true),Path.Combine(root,"remove.png"));
            string tests=ProcessTools.Python(p.App,"--selftest",32000);
            Assert(tests.Contains("OK TESTS"),"integration "+tests);
            Console.WriteLine(tests);
            string newFile=Path.Combine(p.App,"my-notes.txt");
            File.WriteAllText(newFile,"user");
            File.WriteAllText(Path.Combine(p.Data,"player-note"),"data");
            Deployment.Remove(p);
            Assert(File.ReadAllText(prev)=="previous"&&!p.Installed&&!File.Exists(p.Shortcut),"restore");
            Assert(Directory.GetFiles(p.Backup,"my-notes.txt",SearchOption.AllDirectories).Any(),"unknown file retained");
            Assert(File.ReadAllText(save)=="keep"&&File.ReadAllText(Path.Combine(p.Data,"player-note"))=="data","player data");
            Console.WriteLine("PASS uninstall, restore, saves and unknown player files");
            Directory.Move(p.Mod,Path.Combine(root,"previous"));
            Deployment.Install(p,s=>{});
            Assert(p.Installed&&!Directory.Exists(p.Restore),"clean setup");
            Deployment.Remove(p);
            Assert(!Directory.Exists(p.Mod)&&!Directory.Exists(p.App),"clean removal");
            Console.WriteLine("PASS fresh install and uninstall");
            return 0;
        }catch(Exception e){Console.WriteLine(e.ToString());return 1;}
    }
    [STAThread]
    static int Main(string[] args) {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        var p=new Layout();
        try{
#if INSTALLER
            if(args.Length==1&&args[0]=="--verify")return Verify();
            bool created;
            using(var mutex=new Mutex(true,@"Local\CS2CityHall_Setup",out created)){
                if(!created)throw new IOException("已有安装向导正在运行。");
                Application.Run(new SetupWindow(p,false));
            }
#else
            if(args.Length==2 && args[0]=="--uninstall"){
                int pid;
                if(Int32.TryParse(args[1],out pid))try{using(var q=Process.GetProcessById(pid))q.WaitForExit(4000);}catch(ArgumentException){}
                bool free;
                using(var mutex=new Mutex(true,@"Local\CS2CityHall_Setup",out free)){
                    if(!free)throw new IOException("请先关闭安装程序。");
                    using(var l=new Mutex(true,@"Local\CS2CityHall_Player",out free)){
                        if(!free)throw new IOException("请先退出市政厅启动器，然后再次卸载。");
                        Application.Run(new SetupWindow(p,true));
                    }
                }
                return 0;
            }
            if(args.Length==1 && args[0]=="--remove"){StartRemoval();return 0;}
            bool created;
            using(var mutex=new Mutex(true,@"Local\CS2CityHall_Player",out created)){
                if(!created)throw new IOException("市政厅启动器已经打开，请从任务栏切换。");
                if(!p.Installed)throw new IOException("请先运行完整安装包。");
                Application.Run(new LaunchWindow(p));
            }
#endif
        }catch(Exception e){
            if(args.Contains("--verify"))Console.WriteLine(e);
            else MessageBox.Show(e.Message,"CS2 City Hall");
            return 1;
        }
        return 0;
    }
}
}
