// Per-user deployment. The release and the private test use the same paths relative to a profile.
using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using System.Reflection;
using System.Security.Cryptography;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Threading;

namespace CityHall {
internal sealed class Layout {
    public readonly string Root, Data, App, Game, Mod, Backup, Shortcut;
    public bool Lab {get {return Root!=null;}}
    public Layout(string lab=null) {
        Root=lab;
        var local=lab??Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        Data=Path.Combine(local,"CS2-CityHall");
        App=Path.Combine(local,"Programs","CS2 City Hall");
        Game=Path.Combine(lab??Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
            @"AppData\LocalLow\Colossal Order\Cities Skylines II");
        Mod=Path.Combine(Game,"Mods","airimayor");
        Backup=Path.Combine(Data,"Backups");
        Shortcut=Path.Combine(lab??Environment.GetFolderPath(Environment.SpecialFolder.Programs),"CS2 City Hall.lnk");
    }
    public string Exe {get{return Path.Combine(App,"CityHall.exe");}}
    public string Active {get{return Path.Combine(Data,"active");}}
    public string Stop {get{return Path.Combine(Data,"stop");}}
    public bool Installed {get{return File.Exists(Exe)&&File.Exists(Path.Combine(App,".cityhall"));}}
    public bool Busy {get{return !Lab && Process.GetProcessesByName("Cities2").Length>0;}}
    public bool Live {get{return !File.Exists(Stop)&&File.Exists(Active)&&(DateTime.UtcNow-File.GetLastWriteTimeUtc(Active)).TotalSeconds<40;}}
    public bool Old {get{return Directory.Exists(Mod)&&!Installed;}}
    public string Restore {get{return Path.Combine(Backup,"prior-"+Identity());}}
    public string Identity(){
        string id=File.ReadAllText(Path.Combine(App,".cityhall")).Trim();
        Guid guid;
        if(!Guid.TryParseExact(id,"N",out guid))throw new IOException("安装记录已损坏，已保留现有目录。");
        return guid.ToString("N");
    }
}

internal static class Deployment {
    public const string Version="0.1.0-preview.2";
    public const string RegistryName=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\CS2CityHall-Preview";
    public static string Hash(Stream stream) {
        using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(stream)).Replace("-","").ToLowerInvariant();
    }
    public static string Digest(string path){using(var f=File.OpenRead(path))return Hash(f);}
    // A fresh executable can stay open briefly after Windows finishes verifying it.
    static void Relocate(string source,string dest){
        for(int attempt=0;;attempt++){
            try{Directory.Move(source,dest);return;}
            catch(IOException){if(attempt>=12||Directory.Exists(dest)||!Directory.Exists(source))throw;}
            catch(UnauthorizedAccessException){if(attempt>=12||Directory.Exists(dest)||!Directory.Exists(source))throw;}
            Thread.Sleep(100+35*attempt);
        }
    }
    static void SafeDirectory(string path) {
        for(var d=new DirectoryInfo(path);d!=null;d=d.Parent)
            if(d.Exists && (d.Attributes&FileAttributes.ReparsePoint)!=0)throw new IOException("目录含链接，已停止操作。\n"+d.FullName);
    }
    static void Guard(Layout p) {
        if(p.Busy)throw new InvalidOperationException("游戏正在运行。请先保存并退出《城市：天际线 II》，再重试。");
        if(p.Live)throw new InvalidOperationException("请先停止市长，待当前会话结束后重试。");
        foreach(var path in new[]{p.App,p.Data,p.Mod,p.Backup})SafeDirectory(path);
        if(!p.Lab && !Directory.Exists(p.Game))throw new IOException("未找到游戏的用户目录。请先运行游戏一次并正常退出。");
    }
    public static void Expand(string stage){
        using(var data=Assembly.GetExecutingAssembly().GetManifestResourceStream("Bundle")){
            if(data==null)throw new IOException("请使用完整的安装包。");
            using(var expected=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("Digest")))
                if(Hash(data)!=expected.ReadToEnd().Trim())throw new IOException("安装数据校验失败。");
            data.Position=0;
            using(var z=new ZipArchive(data,ZipArchiveMode.Read)){
                foreach(var e in z.Entries){
                    var name=e.FullName;
                    if((!name.StartsWith("app/")&&!name.StartsWith("mod/"))||
                       name.Contains(":")||name.Contains("\\")||name.Split('/').Any(s=>s==""||s==".."||s=="."))
                        throw new InvalidDataException();
                    string file=Path.GetFullPath(Path.Combine(stage,name.Replace('/','\\')));
                    if(!file.StartsWith(stage+"\\",StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
                    Directory.CreateDirectory(Path.GetDirectoryName(file));
                    using(var f=File.Open(file,FileMode.CreateNew,FileAccess.Write))
                    using(var s=e.Open())s.CopyTo(f);
                }
            }
        }
    }
    // Only traverse the two directories just extracted from our own verified bundle.
    static void Manifest(string dir,string id){
        var lines=Directory.GetFiles(dir,"*",SearchOption.AllDirectories).Select(f=>Digest(f)+" "+f.Substring(dir.Length+1)).ToArray();
        File.WriteAllLines(Path.Combine(dir,".files"),lines);
        File.WriteAllText(Path.Combine(dir,".cityhall"),id);
    }
    public static void Check(string dir,string id){
        SafeDirectory(dir);
        if(!File.Exists(Path.Combine(dir,".cityhall"))||File.ReadAllText(Path.Combine(dir,".cityhall"))!=id)
            throw new IOException("现有文件不属于这次安装，已停止操作。");
        foreach(var line in File.ReadAllLines(Path.Combine(dir,".files"))){
            var f=Path.GetFullPath(Path.Combine(dir,line.Substring(65)));
            if(!f.StartsWith(dir+"\\",StringComparison.OrdinalIgnoreCase)||!File.Exists(f)||Digest(f)!=line.Substring(0,64))
                throw new IOException("安装文件已被修改或缺失。\n"+Path.GetFileName(f));
        }
    }
    // Do not delete unknown or modified files. Preserve them in a recovery folder.
    static void Retire(string dir,string id) {
        try {
            if(!Directory.Exists(dir)||File.ReadAllText(Path.Combine(dir,".cityhall"))!=id)return;
            var parents=new HashSet<string>();
            foreach(var line in File.ReadAllLines(Path.Combine(dir,".files"))){
                var f=Path.GetFullPath(Path.Combine(dir,line.Substring(65)));
                if(!f.StartsWith(dir+"\\",StringComparison.OrdinalIgnoreCase))continue;
                SafeDirectory(Path.GetDirectoryName(f));
                if(File.Exists(f)&&(File.GetAttributes(f)&FileAttributes.ReparsePoint)==0&&Digest(f)==line.Substring(0,64))File.Delete(f);
                for(var d=Path.GetDirectoryName(f);d!=dir&&d.StartsWith(dir+"\\",StringComparison.OrdinalIgnoreCase);d=Path.GetDirectoryName(d))parents.Add(d);
            }
            foreach(var d in parents.OrderByDescending(x=>x.Length))
                if(Directory.Exists(d)&&!Directory.EnumerateFileSystemEntries(d).Any())Directory.Delete(d);
            foreach(var name in new[]{".files",".cityhall"})File.Delete(Path.Combine(dir,name));
            if(!Directory.EnumerateFileSystemEntries(dir).Any())Directory.Delete(dir);
        }catch(IOException){}catch(UnauthorizedAccessException){}
    }
    static void Register(Layout p){
        if(File.Exists(p.Shortcut))throw new IOException("开始菜单已有同名快捷方式，已保留原文件。");
        Directory.CreateDirectory(Path.GetDirectoryName(p.Shortcut));
        dynamic sh=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link=sh.CreateShortcut(p.Shortcut);
        link.TargetPath=p.Exe;link.WorkingDirectory=p.App;link.IconLocation=p.Exe+",0";link.Save();
        try{
            if(!File.Exists(p.Shortcut))throw new IOException("快捷方式创建失败。");
            if(p.Lab)return;
            using(var reg=Registry.CurrentUser.CreateSubKey(RegistryName)){
                reg.SetValue("DisplayName","CS2 City Hall · AI 市政厅");
                reg.SetValue("DisplayVersion",Version);
                reg.SetValue("Publisher","CS2 City Hall Community");
                reg.SetValue("InstallLocation",p.App);
                reg.SetValue("DisplayIcon",p.Exe);
                reg.SetValue("UninstallString","\""+p.Exe+"\" --remove");
                reg.SetValue("NoModify",1,RegistryValueKind.DWord);
                reg.SetValue("NoRepair",1,RegistryValueKind.DWord);
            }
        }catch{Unregister(p);throw;}
    }
    static void Unregister(Layout p){
        if(File.Exists(p.Shortcut)){
            dynamic sh=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic link=sh.CreateShortcut(p.Shortcut);
            if(String.Equals((string)link.TargetPath,p.Exe,StringComparison.OrdinalIgnoreCase))File.Delete(p.Shortcut);
        }
        if(!p.Lab)Registry.CurrentUser.DeleteSubKey(RegistryName,false);
    }
    public static void Install(Layout p,Action<string> status,bool testFault=false){
        Guard(p);
        if(Directory.Exists(p.App)||p.Installed)throw new IOException("安装目录已存在。请先从原版启动器卸载，或检查同名文件夹。");
        if(Directory.Exists(p.Mod)&&(!File.Exists(Path.Combine(p.Mod,"airimayor.dll"))||File.Exists(Path.Combine(p.Mod,".cityhall"))))
            throw new IOException("现有模组无法确认来源，未覆盖。请检查 Mods\\airimayor。");
        if(File.Exists(p.Shortcut))throw new IOException("开始菜单已有 CS2 City Hall 快捷方式。");
        string id=Guid.NewGuid().ToString("N");
        var stage=Path.Combine(p.Data,"stage-"+id);
        var app=Path.Combine(stage,"app");var mod=Path.Combine(stage,"mod");
        var prior=Path.Combine(p.Backup,"prior-"+id);
        bool movedOld=false,movedApp=false,movedMod=false;
        status("正在校验并解压运行环境");
        Directory.CreateDirectory(stage);
        try{
            Expand(stage);
            Manifest(app,id);Manifest(mod,id);
            Check(app,id);Check(mod,id);
            string result=ProcessTools.Python(app,"--probe",20000);
            if(!result.Contains("CITYHALL_OK"))throw new IOException("内置运行环境检查未通过。");
            Guard(p);
            Directory.CreateDirectory(Path.GetDirectoryName(p.Mod));
            Directory.CreateDirectory(Path.GetDirectoryName(p.App));
            Directory.CreateDirectory(p.Backup);
            if(Directory.Exists(p.Mod)){
                status("正在备份原有 AIRI Mayor");
                Relocate(p.Mod,prior);movedOld=true;
            }
            status("正在安装游戏模组与市政厅");
            Relocate(app,p.App);movedApp=true;
            if(p.Lab&&testFault)throw new IOException("LAB_ROLLBACK");
            Relocate(mod,p.Mod);movedMod=true;
            Register(p);
        }catch{
            if(movedMod)Relocate(p.Mod,mod);
            if(movedOld)Relocate(prior,p.Mod);
            if(movedApp)Relocate(p.App,app);
            throw;
        }finally{
            Retire(app,id);Retire(mod,id);
            if(Directory.Exists(stage)&&!Directory.EnumerateFileSystemEntries(stage).Any())Directory.Delete(stage);
        }
    }
    public static void Remove(Layout p){
        Guard(p);
        if(!p.Installed)throw new IOException("未找到本次安装。");
        string id=p.Identity(),prior=p.Restore;
        if(Directory.Exists(p.Mod)&&(!File.Exists(Path.Combine(p.Mod,".cityhall"))||File.ReadAllText(Path.Combine(p.Mod,".cityhall"))!=id))
            throw new IOException("游戏模组已变更，已保留现有文件和备份。");
        if(Directory.Exists(prior))SafeDirectory(prior);
        var saved=Path.Combine(p.Backup,"retired-"+Guid.NewGuid().ToString("N"));
        var app=Path.Combine(saved,"app");var mod=Path.Combine(saved,"mod");
        Directory.CreateDirectory(saved);
        bool restored=false;
        try{
            Relocate(p.App,app);
            if(Directory.Exists(p.Mod))Relocate(p.Mod,mod);
            if(Directory.Exists(prior)){Relocate(prior,p.Mod);restored=true;}
            Unregister(p);
        }catch{
            if(restored)Relocate(p.Mod,prior);
            if(Directory.Exists(mod))Relocate(mod,p.Mod);
            if(Directory.Exists(app))Relocate(app,p.App);
            throw;
        }
        Retire(mod,id);Retire(app,id);
        if(!Directory.EnumerateFileSystemEntries(saved).Any())Directory.Delete(saved);
    }
}
}
