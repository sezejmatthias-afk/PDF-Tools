from schema import *
def populate():
 tool('shrink',IMG,'auto',num('kb','每张上限（KB）',500,10,100000),choice('format','输出格式','JPEG|WebP'),num('minq','最低画质',60,10,95,True),flag('scale','必要时等比缩小尺寸'),flag('sequence','按交付顺序编号',False),tag='按目标体积压缩并清除定位',hint='自动移除 EXIF。JPEG 的透明背景会变白。无法达到目标时保留候选并提示。')
 tool('recode',IMG,'auto',formats,quality,tag='JPG、PNG、WebP 等互转')
 tool('resize',IMG,'png',num('width','目标宽度',1600,1,24000),num('height','目标高度',1200,1,24000),choice('mode','适配方式','等比缩小|居中裁剪|补白|拉伸'),num('dpi','DPI 标签',300,30,1200),tag='批量改尺寸、裁剪与补白')
 tool('poster',IMG,'png',text('name','文件名','图片拼接'),num('cols','每行图片数',1,1,40),num('size','单元宽度（像素）',800,50,6000),num('gap','图片间距',10,0,500),combine=True)
 tool('stamp',IMG,'png',text('label','水印文字（支持 {date}）','内部资料'),pos,num('fontsize','字号（像素）',36,8,200),num('alpha','不透明度（%）',72,1,100),tag='图片文字水印与拍摄日期')
 tool('photo',IMG,'png',num('light','亮度（%）',100,1,300),num('contrast','对比度（%）',110,1,300),num('sharp','锐度（%）',100,0,300),flag('gray','转成黑白',False))
 tool('passport',IMG,'jpg',choice('mode','证件照规格','一寸 295×413|二寸 413×579|小二寸 413×531'),flag('print','拼成六寸照片打印版',False),tag='按标准像素裁切或拼版')
 tool('exif',IMG,'auto',choice('mode','操作','清除元数据并另存 PNG|导出 EXIF 文字清单'),hint='清理位置、设备信息和时间。图片中可见的字样需另外处理。')
 tool('tiff',IMG,'auto',choice('mode','处理方式','合并为多页 TIFF|拆分为 PNG'),text('name','合并名称','多页扫描'),combine=True)
 tool('code',IMG,'dir',choice('mode','操作','生成二维码|识别图片中的条码'),text('label','二维码文字或网址'),num('size','单个码点像素数',10,2,48),min=0,combine=True,tag='生成二维码，读取图片内多种条码')
 tool('gif',IMG,'gif',text('name','文件名','图片动图'),num('duration','单帧时长（毫秒）',600,20,10000),num('width','最大宽度',1080,100,3840),combine=True,tag='按列表顺序生成 GIF')
 tool('trans',MEDIA,'auto',choice('format','输出格式','MP4|MP3|WAV|FLAC|WebM|M4A'),tag='批量转换视频与音频')
 tool('audio',MEDIA,'auto',choice('format','输出格式','MP3|WAV|FLAC|M4A'),num('kbps','有损音频码率（kbps）',192,48,320),tag='提取声音或转换音频')
 tool('cutvideo',MEDIA,'auto',num('start','开始秒数',0,0,999999),num('length','片段时长（秒）',30,1,999999),tag='按时间剪取音频或视频片段')
 tool('mvcompress',MEDIA,'mp4',choice('level','压缩强度','均衡|清晰|更小'),choice('height','最大高度','1080|720|480'),tag='按画质和分辨率压缩视频')
 tool('frames',MEDIA,'auto',choice('mode','提取方式','间隔截图|生成 GIF'),num('start','开始秒数',0,0,999999),num('length','截取秒数',12,1,600),num('interval','截图间隔（秒）',3,1,300))
 tool('speech','txt','wav',num('rate','语速（0–20，10 为正常）',10,0,20),tag='用 Windows 已安装语音朗读文本')
 tool('photoShow',IMG,'mp4',text('name','文件名','照片演示'),num('duration','每张停留秒数',3,1,60),combine=True,tag='按图片顺序生成高清演示视频')
 tool('sound',MEDIA,'mp3',num('vol','音量（%）',125,0,300),num('fade','淡入时间（秒）',0,0,60),tag='调整音量与淡入')
 tool('rename','*','same',choice('mode','命名方式','前缀 + 序号|原名前面添加|原名后面添加|查找替换|原名 + 序号'),text('prefix','命名文字或替换为','资料'),text('old','原名中要替换的文字','',True),num('start','起始序号',1),num('digits','序号位数',3,1,9,True),hint='默认保留扩展名与原件。只生成新名称的副本，冲突时自动加序号。')
 tool('dedup','*','xlsx',min=2,combine=True,tag='按 SHA-256 核对并生成报告')
 tool('visualdup',IMG,'xlsx',num('tolerance','视觉差异容差（0–12）',4,0,12),min=2,combine=True,tag='按视觉指纹查找近似图片')
 tool('sort','*','dir',choice('mode','分类依据','扩展名|文件类别|修改月份'),combine=True,hint='只复制到新的分类目录，保留原件。')
 tool('mkdir','txt','dir',min=1,max=1,tag='根据文本清单批量建目录',hint='选择一份文本文件，每行一个文件夹名称。')
 tool('listdir','*','xlsx',flag('hash','计算 SHA-256 校验值'),combine=True)
 tool('zip','*','dir',choice('mode','操作','合并成一个压缩包|每个文件单独打包|分别解压 ZIP'),text('name','压缩包名称','资料合集'),combine=True)
 tool('backup','*','dir',combine=True,tag='复制所选文件并逐个校验')
 tool('diff','txt csv md log json py xml srt','html',min=2,max=2,combine=True,tag='并排查看文本修改')
 tool('time','*','same',text('date','副本修改时间（年月日 时分）','2026-01-01 09:00'),tag='设置副本的修改时间')
 tool('find','txt md csv log pdf docx pptx xlsx','xlsx',text('query','搜索内容'),combine=True,tag='逐项搜索文本并导出命中位置')
 for k,tag in [('snap','打开系统截图与标注'),('record','打开 Windows 录屏选择器'),('mic','打开系统录音机'),('chalk','开启 Windows 放大镜'),('pick','屏幕取色并复制颜色值'),('calc','打开系统计算器')]:
  tool(k,'','',min=0,desktop=True,tag=tag)
populate()
tool('subtitle',MEDIA,'dir',choice('lang','说话语言','中文|自动检测|英文'),choice('model','识别模型','轻量 small|精细 large-v3-turbo'),flag('vad','过滤静音片段'),tag='本机转写，导出 TXT 与 SRT 字幕',hint='使用本机 Whisper 模型。首次加载和长录音识别需要一些时间。')
tool('iwork','pages numbers key','dir',flag('parts','同时提取内嵌图片'),tag='提取 Pages、Numbers、Keynote 自带预览',hint='适用于单文件压缩包，预览可能只有首页。无法还原可编辑版式。')
tool('watch','','',min=0,desktop=True,tag='打开软件期间处理新放入的文件')
for k,name in dict(iwork='苹果文档预览提取',mic='系统录音机',html='PDF 转网页',sound='音量与淡入',virtual='虚拟打印设置',record='系统录屏',device='扫描设备',redact='文字脱敏',read='阅读与批注',calc='计算器与换算').items():S[k]['n']=name
S['crop']['tip']=S['crop']['tip'].replace('永久脱敏','文字脱敏')
for k,name in {'standard':'PDF/A 归档','attach':'提取 PDF 附件','print':'多页拼版','lock':'PDF 加密与解密','repair':'修复 PDF 结构'}.items():S[k]['n']=name
for k,tag in {'shrink':'压至目标体积，移除定位','offimg':'逐页保存为 PNG 或 JPEG','text':'提取可搜索文字到 TXT','clean':'纠偏、增强对比度与黑白化','photo':'调整亮度、对比度与锐度','sort':'按类型、扩展名或月份归类','number':'起始编号、位置与格式','lock':'设置密码或移除已知密码','fig':'提取内嵌图片与页码清单','diffxls':'按主键核对第一张表','subtitle':'本机转写，导出 TXT、SRT 和 VTT'}.items():S[k]['tag']=tag
S['gif']['min']=2
S['time']['opts'][0]['d']=__import__('datetime').date.today().isoformat()+' 09:00'
from routes24 import ROUTES,install_routes
install_routes()
from inlineconfig import upgrade
for t in S.values():
 t.pop('d',None)
 if t['id'] not in ('form','link','mat','read','cutvideo','visualdup','diff','backup','find','chalk','stamp','docmix','slides','sheets','ppt'):continue
 # Use the actual scope for the live product rather than earlier feature briefs.
 t['n']={'form':'填写 PDF 表单','link':'添加书签','cutvideo':'截取音视频','visualdup':'相似图片检查','diff':'文本比较','backup':'复制与校验','find':'文件内容搜索','chalk':'屏幕放大镜','stamp':'图片水印','docmix':'Word 合并','slides':'PPT 选页与排序','sheets':'汇总工作表'}.get(t['id'],t['n'])
upgrade()
from suite import extend
extend()
