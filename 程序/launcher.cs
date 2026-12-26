using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Text;
class PdfTools {
 static string quote(string s) {
  var sb=new StringBuilder("\"");int n=0;
  foreach(char ch in s) {
   if(ch=='\\'){n++;continue;}
   sb.Append('\\',ch=='"' ? n*2+1 : n);n=0;sb.Append(ch);
  }
  return sb.Append('\\',n*2).Append('"').ToString();
 }
 [STAThread]
 static void Main(string[] args) {
  try {
   string app=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"程序");
   string py=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,@".venv\Scripts\pythonw.exe");
   if(!File.Exists(py)) throw new Exception("未找到运行环境。请先在项目文件夹中运行 setup.cmd。");
   string cmd="-B -X utf8 "+quote(Path.Combine(app,"desktop.pyw"));
   foreach(string a in args)cmd+=" "+quote(a);
   var start=new ProcessStartInfo(py,cmd){WorkingDirectory=app,UseShellExecute=false,CreateNoWindow=true};
   Process.Start(start);
  } catch(Exception ex) { MessageBox.Show(ex.Message,"PDF工具",MessageBoxButtons.OK,MessageBoxIcon.Error); }
 }
}
