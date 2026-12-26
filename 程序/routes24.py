"""Map each PDF24 Toolbox verb to one user task. No shell input from the view."""
from schema import *
# Every user-facing verb of the installed Toolbox is grouped exactly once.
ROUTES={
 'merge':{'merge':'合并文件'},'compress':{'compress':'调整压缩','webOptimize':'优化网页加载'},
 'editpdf':{'edit':'编辑页面内容'},'officepdf':{'convertToPdf':'将文件转成 PDF'},
 'word':{'convertPdfTo':'选择导出格式'},'lock':{'protect':'设置打开密码','unlock':'移除已知密码'},
 'split':{'split':'拆分文件'},'layout':{'rotatePages':'旋转','removePages':'删页','extractPages':'提取页面','sortPages':'重新排序'},
 'imgpdf':{'imagesToPdf':'图片转 PDF'},'pdfimg':{'pdfToImages':'输出页面图片'},'fig':{'extractImages':'提取内嵌图片'},
 'attach':{'extractAttachments':'导出附件'},'application':{'createJobApplication':'编排申请材料'},
 'flatten':{'flatten':'固定表单和批注'},'mark':{'addWatermark':'设置水印'},'number':{'addPageNumbers':'添加页码'},
 'overlay':{'overlay':'叠加信纸'},'diffpdf':{'compare':'对比两个版本'},'signpdf':{'sign':'放置手写签名'},
 'read':{'annotate':'手写与标注'},'redact':{'blacken':'框选遮盖区域'},'crop':{'crop':'拖动裁切边界'},
 'properties':{'removeMetadata':'清除元数据','editMetadata':'编辑属性'},
 'invoice':{'createInvoice':'制作发票','createInvoiceVisually':'可视化排版','createElectronicInvoice':'生成电子发票','validateElectronicInvoice':'校验电子发票'},
 'print':{'nup':'多页合一'},'papersize':{'changePdfPageSize':'更改纸张大小'},'link':{'editBookmarks':'编辑书签树'},
 'repair':{'repair':'修复文件'},'standard':{'validatePdfa':'检查 PDF/A 规范'},'form':{'makeFillable':'设计可填写的表单'}
}
ROUTES['textpdf']={'convertToPdf':'其他文件转 PDF'}
for k in ['ppt','text','table','html','export24']:ROUTES[k]={'convertPdfTo':'选择导出格式'}
def install_routes():
 def add(id,n,ic,cat,types,out,tag,tip,*args):
  ALL[id]=dict(id=id,n=n,ic=ic,cat=cat,tag=tag,src='P',k='PDF24 Creator '+tip,stage=1)
  tool(id,types,out,*args,hint=tip)
 add('editpdf','编辑 PDF','file-pen-line','pdf',PDF,'','添加文字、图片和形状','编辑 PDF，添加文字、图片、签名和表单。')
 add('signpdf','手写签名','pen-line','pdf',PDF,'','手绘签名或放置签名图片','在签字板中绘制或放置签名，检查位置再另存。图形签名不包含证书验证。')
 add('application','求职材料排版','briefcase-business','pdf',PDF+' '+IMG+' '+DOC,'','按申请材料类型编排文档','在本窗口排版申请材料，按申请信、简历和附件整理。普通拼接使用合并 PDF。')
 add('invoice','发票制作与校验','receipt-text','office','pdf xml','','发票排版、生成与格式校验','制作费用明细，转换和检查发票文件。适用于其支持的电子发票标准，不提供税务平台开票或真伪核验。')
 add('papersize','调整 PDF 纸张','scaling','pdf',PDF,'pdf','统一 A4、A3 或自定义尺寸','由 PDF24 等比适配目标纸张。自定义尺寸示例为 210x297mm。',choice('paper','纸张规格','A4|A3|A5|Letter|自定义'),choice('orientation','纸张方向','自动|纵向|横向'),text('custom','自定义宽高','210x297mm'),pwd)
 add('textpdf','文本转 PDF','file-type','convert','txt log md','pdf','TXT、日志和 Markdown 转 PDF','使用 PDF24 本机排版组件。只处理纯文本与不依赖外部资源的 Markdown。')
 add('export24','PDF 特殊格式导出','file-output','convert',PDF,'dir','导出 EPUB、Markdown、SVG 或图像型 PDF','SVG 每页单独保存。图像型 PDF 将页面转成图像，不能替代脱敏。',choice('kind','导出为','Markdown|EPUB|逐页 SVG|图像型 PDF'),pages,pwd)
 S['standard']['n']='PDF/A 归档与校验';S['standard']['tag']='生成归档副本或查看 veraPDF 报告'
 S['standard']['tip']='选择目标规范。归档输出会检查文字和版面页数，再用本机 veraPDF 检查。只校验模式输出 HTML 报告，不修改原件。'
 S['standard']['opts'].insert(0,choice('mode','操作','生成归档 PDF 并校验|只校验原件并输出报告|仅生成归档候选'))
 S['standard']['k']+=' 验证 合规 veraPDF'
 S['layout']['opts'][0]['v']+=['清除空白页（PDF24）','自动转正文字页（PDF24）']
 S['layout']['opts'].insert(1,choice('tolerance','空白判断','常规|严格|宽松'))
 S['layout']['tip']+=' 清除空白页与自动转正适用于整份文件。'
 S['layout']['k']+=' 空白页 删除白页 自动转正'
 S['compress']['opts'][0]['v'].append('优化网页加载（PDF24）')
 S['compress']['k']+=' 线性化 网络优化 网页加载'
 S['word']['opts'][0]['v']+=['PDF24 自动还原','PDF24 流式文字','PDF24 固定版面']
 S['table']['opts'][0]['v']+=['PDF24 按表格导出','PDF24 按页面导出']
 S['ppt']['opts'].insert(0,choice('mode','转换方式','整页图片|PDF24 转换'))
 S['ppt']['tip']='整页图片保留外观，不能逐个编辑文字。也可改用 PDF24，注意核对字体和排版。'
 S['html']['opts'].insert(0,choice('mode','导出方式','保留版面|PDF24 完整网页|PDF24 纯文字'))
 for id in ('pdfimg','text'):S[id]['opts'].insert(0,ce.copy())
 ocr['v'].append('PDF24 · Tesseract')
 for id in ('ocr','table','batchfield'):
  fields=S[id]['opts']
  fields.insert(next(i for i,t in enumerate(fields) if t['k']=='engine')+1,choice('languages','PDF24 离线识别语言','简体中文和英文|繁体中文和英文|英文',True))
 S['virtual'].update(n='PDF 虚拟打印',tag='PDF24 打印机、打印设置和帮助')
 S['crop'].update(n='裁剪 PDF 页边',tag='按毫米裁掉四周的可见边缘')
 S['form'].update(n='PDF 表单',tag='填写字段或设计可填写表单',tip='可视化设计表单，也可按字段名称填写。')
 S['form']['k']+=' 创建表单 制作表单 可填写'
 S['compress']['tip']+=' 优化网页加载会调整文件结构，大小可能增加。'
 S['table']['tip']+=' PDF24 导出适用于文字型 PDF，使用原工作表结构，不附来源列。'
 for k,t in S.items():
  if k in ROUTES:t['k']+=' PDF24 '+' '.join(ROUTES[k].values())
