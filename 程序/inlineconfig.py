from schema import *

def upgrade():
 S['ocr'].update(tag='截图、批量识别与逐页校对',tip='自动选择优先使用本机 Umi-OCR。截图和粘贴直接校对，批量文件先按所选格式输出。校对稿另存。')
 S['ocr']['k']+=' 截图识别 屏幕取字 粘贴识别 OCR 图片转文字 校对 批量识别 Umi-OCR 低置信度'
 S['snap'].update(tag='框选屏幕，复制图片或提取文字',tip='与文字识别共用同一个截图入口。需要系统标注时可从文字识别的更多选项打开。')
 # Private JSON uses the same memory-only transport as a document password.
 private=field('payload','编辑内容（仅在本次任务使用）','password')
 for id in ['editpdf','signpdf','invoice','application']:
  t=S[id];t.update(desktop=False,combine=True,min=1,max=1,out='pdf',opts=[text('name','结果文件名'),private,pwd])
 S['editpdf'].update(tip='在同一个页面上加字、贴图、签名、批注、框选脱敏和裁剪，也可设计表单或编辑书签。',tag='文字、签名、批注、表单和裁剪')
 S['editpdf']['k']+=' 高亮 画笔 手写 签名 脱敏 画框 遮盖 裁剪 图片 表单 书签 矩形'
 S['signpdf'].update(tip='在编辑区手写或导入图片，拖到目标位置。图形签名不包含数字证书。')
 S['application'].update(max=0,opts=[text('name','结果文件名','申请材料'),flag('cover','添加封面和目录'),private,pwd],tip='按材料顺序添加简历、申请信和证明。可自定义封面、分节标题和目录，输出一份带书签的 PDF。')
 S['invoice'].update(min=0,max=2,opts=[choice('mode','制作方式','排版账单|从 XML 生成|校验电子发票'),choice('format','文件格式','普通 PDF|ZUGFeRD EN16931|XRechnung CII|XRechnung UBL'),text('name','结果文件名'),private],tip='填写明细预览普通账单，或让 PDF24 在本机转换和检查电子发票。仅处理文件格式，不提供税务开票或真伪鉴定。')
 S['invoice']['k']+=' 报价单 明细 对账单 电子发票'
 for k,n,tip in [
  ('form','PDF 表单','打开可视化编辑，点选已有字段填写，或画出新文本框和复选框。也可在下方按字段名批量填写。'),
  ('link','编辑 PDF 书签','可视化编辑可添加、改名、移动和删除书签，也可按下方清单批量创建。'),
  ('read','PDF 批注','可视化编辑支持画笔、高亮和手写。批量处理可按关键词添加批注。'),
  ('redact',S['redact']['n'],'可视化编辑可框选删除文字和图像区域，批量处理可按文字匹配。导出后复查搜索结果、附件与文档属性。'),
  ('crop',S['crop']['n'],'可视化编辑可框选保留区域，批量处理可输入页边距。裁剪仅改变可见边界。')]:
  S[k].update(n=n,tip=tip)
