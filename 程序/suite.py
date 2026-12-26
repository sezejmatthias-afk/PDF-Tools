"""Common options and task aliases for the local office suite."""
from schema import *
def extend():
 def values(id,key,*extra):
  f=next(f for f in S[id]['opts'] if f['k']==key)
  f['v']=f['v']+list(extra)
 def before(id,*args):S[id]['opts'][:0]=list(args)
 def after(id,*args):S[id]['opts'].extend(args)
 def info(id,tag,tip='',name=''):
  S[id]['tag']=tag
  if tip:S[id]['tip']=tip
  if name:S[id]['n']=name
 extra=['odt','rtf','ods','odp']
 for k in ('merge','officepdf','offimg','text'):S[k]['types']+=extra
 info('officepdf','Word、表格、演示和开放文档转 PDF','使用本机 Office 输出 PDF。支持 ODT、ODS、ODP 和 RTF，复杂版式请核对。')
 after('merge',flag('pad','双面打印时让每份材料从奇数页开始',False))
 before('mark',choice('mode','水印类型','文字|图片'),field('art','选择水印图片','asset'),num('ratio','图片宽度占页面（%）',35,2,100))
 after('mark',choice('pos','水印位置','居中|左上|右上|左下|右下'))
 info('mark','批量添加文字或图片水印','可选择透明 PNG 图章，用不透明度控制深浅。原件保留。可用「水印管理」移除本工具加的水印。')
 before('link',choice('mode','添加方式','按清单加书签|按文字批量加链接|在指定位置添加链接'),text('match','匹配或显示的文字'),text('target','跳转到网址或页码，例如 3'),choice('pos','显示位置','右下|底部居中|左下|左上|顶部居中|右上|居中|自定位置'),num('x','左边距（毫米）',15,0,1500),num('y','上边距（毫米）',15,0,1500),num('pt','字号（磅）',12,6,72,True),choice('tone','文字颜色','蓝色|黑色|红色|绿色',True),flag('underline','显示下划线',True,True),choice('parity','适用页面','全部|奇数页|偶数页',True),pages,field('external','链接到其他本地 PDF（目标填页码）','asset','',None,True))
 before('unmark',choice('mode','移除范围','本工具添加的水印|指定嵌入图片'),field('fingerprint','选择有权移除的图片','embedded'))
 info('unmark','移除自有水印或指定的重复图片','选择第一份文档中的嵌入图像，按图像内容匹配。所选图片在各份文档中出现的所有位置都会被移除。请核对副本。整页扫描、水印与背景融为一体时无法单独移除。','水印管理')
 values('passport','mode','小一寸 260×378','大一寸 390×567','大二寸 413×626','方形 600×600')
 after('passport',choice('format','保存格式','JPEG|PNG|TIFF|BMP'))
 S['passport']['out']='auto'
 after('photoShow',choice('motion','动画方式','静态切换|缓慢推近|缓慢拉远'))
 S['photoShow']['types'].append('pdf')
 info('photoShow','图片或 PDF 页面生成演示视频','每张图或 PDF 的每一页按顺序播放，可选推近、拉远动画。输出 1080p 无声 MP4。')
 after('listdir',flag('speed','附加保存位置读写测试（临时写入 32 MB）',False))
 info('listdir','目录、文件校验和读写速度','清单包含文件名、路径、大小和时间。勾选速度测试会在结果盘写入和回读一个临时文件，完成即清理。读数受系统缓存影响。')
 S['listdir']['k']+=' 磁盘测速 读写测试 U盘'
 S['photoShow']['k']+=' 视频动画 幻灯片 电子相册 动画演示'
 info('passport','一寸、二寸等照片裁剪与拼版','以所示像素和 300 DPI 导出。需要自定宽高可选「尺寸与裁剪」。')
 info('link','添加书签或给关键词绑定网址和页码','输入要匹配的可搜索文字，再填完整的 http、https 网址或本文档页码。书签示例为 1 首页,3 附件。','书签与链接')
 after('lock',flag('printing','允许打印'),flag('copying','允许复制文字和图片'),flag('changing','允许编辑和批注'),field('owner','权限密码（限制权限时必填）','password'))
 info('lock','打开密码与打印、复制和修改权限','限制权限时另设不同的权限密码。请保管好两个密码。阅读器对权限的支持有差异。')
 for id in ['offimg','pdfimg']:values(id,'format','BMP','TIFF','WebP')
 info('pdfimg','逐页输出 PNG、JPG、TIFF、BMP 或 WebP','BMP、TIFF 和 WebP 由内置渲染器处理。可设置分辨率和页码范围。')
 info('offimg','逐页导出为 PNG、JPG、TIFF 等图片')
 before('word',choice('format','文档格式','DOCX|DOC'))
 S['ebook'].update(types=MORE.split()+['pdf','chm'],out='auto')
 before('ebook',choice('format','输出格式','自动|PDF|MOBI'),pwd)
 info('ebook','PDF、EPUB、MOBI 与 CHM 电子书','自动模式将 PDF 转为 MOBI，其他电子书转为 PDF。EPUB 也可转 MOBI。MOBI 优先重排文字，扫描页保留为图片。CHM 只提取正文，版式会变化。PDF 转 EPUB 在「PDF 特殊格式导出」。')
 values('html','mode','离线翻页书')
 info('html','网页版或单文件离线翻页书','翻页书按原页呈现，左右键或点击翻页。可断网阅读，不含原文件和可编辑文字。')
 values('export24','kind','SWF 逐帧演示')
 info('export24','EPUB、SVG、Markdown、图像 PDF 与 SWF','SWF 仅作旧格式导出，逐页一帧，无脚本。日常演示推荐「PDF 转网页 → 离线翻页书」。')
 S['recode']['types']+=['ico','dcm','dicom','jfif','avif','tga','ppm','pgm','pcx','jp2']
 values('recode','format','ICO','GIF','AVIF')
 after('recode',num('frame','多帧图片取第几帧',1,1,65535,True))
 info('recode','常见图片、HEIC、ICO 和 DICOM 转换','动画和多页图默认取首帧，可在高级选项换帧。ICO 生成多尺寸图标。DICOM 仅供办公预览，图像内可能有个人信息。')
 values('trans','format','MOV','MKV','AVI','AAC','OGG','Opus','WMA')
 values('code','mode','生成一维条码','生成二维条码')
 after('code',choice('linear','一维编码','Code128|Code39|EAN13|EAN8|UPCA|ITF|Codabar'),choice('matrix','二维编码','PDF417|DataMatrix|Aztec'))
 S['code']['opts'][1]['n']='要编码的文字、数字或网址'
 S['code']['opts'][2]['n']='放大倍数（像素 / 模块）'
 info('code','二维码、商品条码、PDF417 等制码和识读','商品条码请填合法数字和校验位。Code128 适合编号，中文可用二维码。识别模式批量读取图片，导出 Excel。')
 before('stamp',choice('mode','显示内容','文字|拍摄日期|拍摄日期和时间|文件修改时间'))
 info('stamp','文字水印和拍摄时间戳','优先读 EXIF 拍摄时间，缺失时取文件修改时间并在结果提示。自定义文字支持 {date}。','图片水印与时间戳')
 after('photo',choice('effect','特效','原色|怀旧|反色|浮雕|轮廓|柔焦|自动对比度'),flag('mirror','水平翻转',False,True))
 info('photo','批量调色、镜像和特效处理')
 values('exif','mode','修改 JPEG 的 EXIF')
 after('exif',text('maker','作者（留空保留）'),text('taken','拍摄时间，例如 2026-01-08 09:30:00'),flag('nogps','移除 GPS 定位信息'))
 info('exif','查看、移除或修改照片信息','修改模式仅支持 JPEG。直接更新副本的 EXIF，不重新压缩画面。作者支持英文和数字。清除模式另存 PNG，图片内可见的文字仍会保留。')
 values('shrink','format','无损 PNG','无损 WebP')
 info('shrink','按目标大小压缩或无损优化图片','无损模式保留当前帧的 8 位显示像素，清除元数据。尺寸不变，文件可能变大。多页文件请先拆分。')
 after('dedup',choice('mode','判重方式','文件内容完全相同|音频采样一致'))
 info('dedup','按文件内容或解码后的声音查重','音频模式统一转为 44.1 kHz 双声道后比较，不受标签影响。只生成清单，重编码、静音长短或音量变化可能导致漏报。')
 info('watch','自动复制、校验或处理新增文件')
 values('zip','mode','分别解压 ZIP、7Z、RAR 等')
 info('zip','压缩 ZIP 或分别解压常用格式','可解压未加密的 ZIP、7Z、RAR、TAR、GZ 和 BZ2。为防止覆盖，结果放在独立目录。')
 for id,n,tag in [('snap','截图与标注','框选屏幕、画线标记或识别文字'),('record','屏幕录制','框选录制为 MP4 或 GIF'),('mic','录音','麦克风录音，保存 WAV'),('calc','计算器与换算','科学计算、常用单位换算'),('chalk','白板与放大镜','画板、截图标注、思维导图与放大')]:
  info(id,tag,tag,n)
 for id,kw in dict(ebook='Kindle EPUB转MOBI PDF转MOBI CHM转PDF 电子书转换',word='PDF转Pages DOC DOCX',table='PDF转Numbers',ppt='PDF转Keynote',html='3D 翻页 演示',dedup='重复音频文件 音乐去重',stamp='图片加时间戳',photo='改图 特效处理',mark='图片水印',lock='权限 禁止复制 限制打印',recode='PNG转ICO HEIC转JPG DICOM dcm 图标',link='PDF批量加链接 超链接',code='条码制作 PDF417 Code128 EAN13',record='GIF录屏 录制视频',chalk='黑板 涂鸦 屏幕批注 思维导图 脑图 提纲',zip='RAR 7z 批量解压缩',watch='自动复制').items():S[id]['k']+=' '+kw
 S['virtual'].update(desktop=False,min=1,types=['pdf']+IMG.split()+S['officepdf']['types'],out='pdf',opts=[pages,dpi,flag('turn','按纸张方向自动旋转'),pwd])
 for toolid in ('officepdf','offimg','virtual','merge'):
  after(toolid,choice('presentation','普通 PPTX 转换组件','自动（优先 WPS 演示）|仅用 WPS 演示|Microsoft PowerPoint',True))
 info('virtual','本机虚拟打印，自动保存 PDF','使用 Microsoft Print to PDF 的纸张设置，打印为页面图像。要保留可搜索文字，优先选 Office 转 PDF 或普通 PDF 编辑。无需更改默认打印机。')
 info('device','在本窗口连接扫描仪或导入扫描件','连接兼容 WIA 的设备，读取一张图片并继续识别或排版。')
 info('pick','框选后点击像素取色，复制 HEX 或 RGB','颜色只取自你框选的画面。')
 from suite_map import build
 build()
