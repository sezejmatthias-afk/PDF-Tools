"""工具定义。桌面、命令行和 Skill 共用这些选项与输入约束。"""
import json,re,os,sys
from pathlib import Path
APP=Path(__file__).resolve().parent
ROOT=APP.parent
INSTALLED=(ROOT/'runtime/python.exe').is_file()
PROFILE=(Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData/Local')/'PDF-Tools' if INSTALLED else ROOT)
if not INSTALLED:sys.path.insert(0,str(ROOT/'组件'/'python'))
DATA=Path(os.environ.get('PDFTOOLS_DATA') or PROFILE/'用户数据').resolve()
CAT=json.loads((APP/'catalog.json').read_text(encoding='utf-8'))
CATS=CAT['cats']
ALL=CAT['tools']
S={}
PDF='pdf'
IMG='jpg jpeg png bmp webp gif tif tiff heic heif'
DOC='docx doc xlsx xls pptx ppt'
MEDIA='mp4 mkv mov webm avi m4v ts flv wmv mpg mpeg mp3 wav m4a aac flac ogg opus wma aiff'
MORE='epub mobi cbz xps fb2'
def field(key,label,kind='text',d='',extra=None,adv=False):
 return dict(k=key,n=label,t=kind,d=d,v=extra,adv=adv)
def num(k,n,d=1,lo=0,hi=65535,adv=False):return field(k,n,'num',d,[lo,hi],adv)
def choice(k,n,l,adv=False):
 items=l.split('|')
 return field(k,n,'select',items[0],items,adv)
def flag(k,n,d=True,adv=False):return field(k,n,'bool',d,None,adv)
def text(k,n,d='',adv=False):return field(k,n,'text',d,None,adv)
def tool(id,types,out,*fields,min=1,max=0,combine=False,hint='',tag=None,desktop=False):
 s=ALL[id].copy()
 s.update(types=types.split(),out=out,opts=list(fields),min=min,max=max,combine=combine,tip=hint,desktop=desktop)
 if tag:s['tag']=tag
 S[id]=s
pages=text('pages','页码范围，留空为全部','',True)
dpi=num('dpi','分辨率（DPI）',150,72,600)
quality=num('quality','画质（1–100）',85,1,100)
pwd=field('password','原密码（加密时填写）','password','',None,True)
pos=choice('pos','位置','右下|底部居中|左下|左上|顶部居中|右上|居中')
ocr=choice('engine','文字识别组件','自动选择|内置 RapidOCR|Umi-OCR',True)
ce=choice('engine','PDF 组件','内置处理|PDF24 Creator',True)
rfile=IMG+' '+PDF
formats=choice('format','输出格式','PNG|JPEG|WebP|TIFF|BMP')
imgs=IMG.split()
tool('merge',PDF+' '+IMG+' '+DOC,'pdf',text('name','输出文件名','合并材料'),flag('bookmarks','按文件名生成书签'),ce,pwd,min=2,combine=True,hint='按列表顺序合并。可混合 PDF、图片和 Office 文档，拖动文件或点箭头调整先后。')
tool('split',PDF,'dir',choice('mode','拆分方式','按页数或自定义范围|按一级书签'),num('step','每份页数',1,1,99999),text('groups','自定义分组（优先）'),pwd,hint='例如 1-3,4,5-8 会导出三份。按一级书签拆分时，每章单独保存，章前的页面也会保留。')
tool('layout',PDF,'pdf',choice('mode','整理方式','保留并按所填顺序排列|删除指定页|倒序排列|只留奇数页|只留偶数页'),text('pages','指定页，例如 3,1,5-8'),choice('rotate','顺时针旋转输出页面','0°|90°|180°|270°'),text('turns','单页额外旋转，如 1=90,3=180','',True),pwd,hint='添加一份 PDF 后可打开缩略图整理页面。页码可以重复或倒序，单页旋转按输出顺序计算。',tag='选页、删页、旋转与重排')
tool('compress',PDF,'pdf',choice('level','压缩方案','均衡 · 150 DPI|清晰 · 220 DPI|精简 · 96 DPI|无损整理'),flag('keep','压缩无收益时保留原始质量'),ce,pwd,hint='优先保留文字与矢量内容。输出结果会显示实际大小，已充分压缩的文件可能变化很小。')
tool('number',PDF,'pdf',text('pattern','页码样式','第 {n} 页 / 共 {total} 页'),num('first','起始编号',1),pos,num('fontsize','字号',11,6,80,True),pages,pwd)
tool('mark',PDF,'pdf',text('label','水印内容','内部资料'),num('alpha','不透明度（%）',24,1,100),num('fontsize','字号',43,8,220),flag('diagonal','倾斜显示'),pages,pwd,tag='文字水印与透明度')
tool('fig',PDF,'dir',num('minside','最短边至少（像素）',80,0),flag('index','附来源页码清单'),pages,pwd,hint='按文件导出内嵌的位图并去重。需要整页或矢量内容时用“PDF 转图片”。')
tool('lock',PDF,'pdf',choice('mode','操作','设置或更改打开密码|移除已知密码'),field('password','原密码（如有）','password'),field('newpass','新打开密码','password'),hint='只处理有权操作的文件。密码不会保存到任务记录。')
tool('read',PDF,'pdf',choice('mode','批注方式','高亮搜索词|添加便笺'),text('label','关键词或便笺内容'),pages,pwd,tag='翻页阅读、搜索高亮与便笺',hint='点击文件缩略图可翻页阅读。填写内容后生成批注副本。')
tool('cut',PDF,'pdf',choice('mode','分割方向','左右|上下'),num('ratio','分割位置（%）',50,5,95),flag('backward','反转每对页面顺序',False),pwd)
tool('crop',PDF,'pdf',num('top','上边裁去（毫米）',5,0,300),num('bottom','下边裁去（毫米）',5,0,300),num('left','左边裁去（毫米）',5,0,300),num('right','右边裁去（毫米）',5,0,300),pages,pwd,tag='按毫米裁剪页面边距',hint='裁剪只改变显示区域。移除敏感内容请用“永久脱敏”。')
tool('print',PDF,'pdf',choice('grid','每张纸的页面数','2 页横排|4 页|6 页|9 页'),num('gap','页间距（点）',8,0,40),pwd,tag='A4 多页合一拼版')
tool('link',PDF,'pdf',text('list','书签，每项用逗号分开','1 首页'),flag('keep','保留原书签'),pwd,hint='例如 1 首页,3 第一章,12 附件。标题前是目标页码。',tag='按页码添加 PDF 书签')
tool('unmark',PDF,'pdf',pwd,tag='移除本软件添加的水印',hint='仅移除由本工具制作并保留来源标识的文字水印。')
tool('redact',PDF,'pdf',field('label','要移除的准确文字','password'),pages,pwd,tag='移除匹配的可检索文字',hint='仅对可搜索文字做物理删改，清除元数据与附件。图片、变体和隐藏层请另行核查，提交前务必人工复查。')
tool('diffpdf',PDF,'dir',num('threshold','像素差异容差',32,0,255),pwd,min=2,max=2,combine=True,tag='逐页高亮视觉差异')
tool('form',PDF,'pdf',text('label','字段名=内容，多项用分号隔开'),flag('bake','填写后将字段固定',False),pwd,tag='填写已有 PDF 文本字段')
tool('repair',PDF,'pdf',pwd,tag='重建可读取 PDF 的文件结构')
tool('properties',PDF,'pdf',flag('clear','清除现有元数据'),text('title','新标题（选填）'),text('author','作者（选填）'),pwd)
tool('attach',PDF,'dir',pwd,tag='提取内嵌附件到独立目录')
tool('overlay',PDF,'pdf',choice('layer','第二份文件的位置','作为信纸背景|覆盖到前景'),flag('repeat','重复使用模板的第一页'),pwd,min=2,max=2,combine=True,hint='第一份放正文，第二份放模板。白底图片可能遮住底层，建议用透明背景的模板。')
tool('flatten',PDF,'pdf',flag('annots','固定批注'),flag('widgets','固定表单'),pwd)
tool('word',PDF,'docx',choice('mode','还原策略','保留排版（文字型 PDF）|优先可编辑文字|整页保留外观（图片）'),pages,pwd,hint='复杂表格或图文混排可能重排。扫描件请先做 OCR，或选择整页图片模式。')
tool('table',rfile,'xlsx',choice('mode','识别方式','优先识别表格|仅提取文字型表格|按文字坐标分列'),flag('source','附上来源和页码'),pages,ocr,pwd,hint='扫描页会按识别文字的位置估算行列。请重点复核金额、日期、前导零与合并单元格。')
tool('officepdf',DOC,'pdf',flag('bookmarks','Word 按标题建立书签'),hint='使用本机 Microsoft Office 另存为 PDF，采用文档已有的打印范围。')
tool('imgpdf',IMG,'pdf',text('name','输出文件名','图片合集'),choice('paper','纸张','适应原图|A4 自动横竖|A4 纵向'),num('margin','页边距（毫米）',0,0,40),combine=True)
tool('pdfimg',PDF,'dir',choice('format','图片类型','PNG|JPEG'),dpi,pages,pwd)
tool('virtual','','',min=0,desktop=True,tag='查看系统打印机与打印方法')
tool('standard',PDF,'pdf',choice('version','目标规范','PDF/A-2b|PDF/A-1b|PDF/A-3b'),pwd,hint='使用 Ghostscript 生成不带密码的归档候选。正式提交前请用独立验证器校验。',tag='导出 PDF/A 归档候选')
tool('ppt',PDF,'pptx',dpi,pages,pwd,tag='每页作为一张幻灯片',hint='使用整页图片保留版面，文字和图形不能单独编辑。')
tool('offimg',DOC,'dir',choice('format','图片类型','PNG|JPEG'),dpi)
tool('text',DOC+' '+PDF+' '+MORE,'txt',pages,pwd,hint='提取原有文字层，图片或扫描文件请使用文字识别 OCR。')
tool('html',PDF,'html',pages,pwd,tag='PDF 导出为离线 HTML')
tool('ebook',MORE,'pdf',tag='EPUB、MOBI 等阅读格式转 PDF')
tool('legacy','doc xls ppt','same',tag='旧 Office 格式升级为新版')
tool('ocr',rfile,'auto',choice('format','识别结果','可搜索 PDF|纯文本 TXT|Word 文档|Markdown|CSV 坐标表|JSONL 识别记录|可搜索 PDF + PDF/A'),flag('skip','跳过已有文字层的页面'),flag('deskew','自动校正轻微倾斜',False),ocr,choice('reading','文本导出顺序','按行阅读|左右双栏|保留识别顺序',True),num('omit','页眉页脚各忽略（%）',0,0,35,True),pages,pwd,hint='内置中英文识别，可批量处理图片、截图和扫描文档。完成后可核对不确定的文字并另存校对稿。')
tool('clean',rfile,'pdf',choice('color','图像处理','增强对比度|灰度|黑白|保留颜色'),flag('deskew','校正轻微倾斜'),dpi,pwd,hint='生成新的扫描图像 PDF。此步骤会把原页面转换为图片，识别请在之后执行。')
tool('batchfield',rfile,'xlsx',text('fields','要提取的字段，用逗号分隔','单据编号,日期,金额'),ocr,pwd,hint='匹配标签后面的同一行文字。空值标记待核对，适合版式相同的表单。')
tool('device','','',min=0,desktop=True,tag='打开 Windows 扫描设备向导')
tool('docmix','docx','docx',text('name','合并后的文件名','合并文档'),flag('break','各份文档另起一页'),min=2,combine=True,tag='合并多个 Word 文档')
tool('docstyle','docx','docx',text('font','正文中文字体','宋体'),num('fontsize','正文字号（磅）',12,6,60),num('space','行间距（百分比）',150,100,300),tag='统一 Word 正文段落格式')
tool('fill','docx xlsx','dir',min=2,max=2,combine=True,tag='Excel 名单批量填入 Word 模板',hint='选一份 DOCX 和一份 XLSX。模板占位符用 {{姓名}}，首行含同名列。表格和正文内占位段采用首段文字格式。')
tool('docexam','docx xlsx pptx','txt',tag='检查批注、修订、作者和外链')
tool('sheets','xlsx','xlsx',text('name','汇总工作簿名','数据汇总'),choice('mode','整理方式','按表头合并数据|每个来源表独立存放'),flag('source','追加来源列'),combine=True,tag='按列名或工作表合并',hint='数据整理类操作使用已保存的公式计算结果，另存纯数据副本，不复制宏、样式或公式。')
tool('cleanxls','xlsx','xlsx',flag('strip','清理字符串两端空格'),flag('blank','删除空白行'),flag('unique','删除完全相同的行'),tag='清理空行、空格和重复行',hint='导出纯数据工作簿，保留原工作簿供对照。')
tool('diffxls','xlsx','xlsx',num('key','主键列序号',1,1,16384),min=2,max=2,combine=True,hint='按第一张工作表、首行标题进行核对，检查重复键及变化项。')
tool('csv','csv tsv xlsx','auto',choice('enc','CSV 编码','UTF-8 BOM|GB18030|UTF-8'),tag='CSV、TSV 与 XLSX 互转',hint='文本导入为工作簿，Excel 的第一张表导出为 CSV。')
tool('slides','pptx','pptx',text('pages','保留页与顺序，例如 1,4,2-3'),tag='提取或重排幻灯片')
tool('assets','docx pptx xlsx','dir',tag='导出内嵌图片及音视频')
tool('shrinkdoc','docx pptx xlsx','same',quality,tag='压缩 Office 内嵌 JPEG 图片')
