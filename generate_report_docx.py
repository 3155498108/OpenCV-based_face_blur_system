"""生成课程报告 Word 文档"""

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn

def set_font(paragraph, font_name='宋体', font_size=Pt(10.5)):
    """设置段落字体"""
    run = paragraph.add_run('')
    run.font.name = font_name
    run.font.size = font_size
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    return run

def add_heading(doc, text, level=1):
    """添加标题"""
    heading = doc.add_heading(text, level=level)
    heading.alignment = WD_PARAGRAPH_ALIGNMENT.LEFT
    for run in heading.runs:
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    return heading

def add_normal_paragraph(doc, text, indent=True):
    """添加正文段落"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = '宋体'
    run.font.size = Pt(10.5)
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)  # 首行缩进 2 字符
    p.paragraph_format.line_spacing = 1.5
    return p

def add_code_block(doc, code_text):
    """添加代码块"""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1)
    run = p.add_run(code_text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Consolas')
    p.paragraph_format.line_spacing = 1.2
    return p

def generate_report():
    doc = Document()

    # 设置页面
    section = doc.sections[0]
    section.page_height = Cm(29.7)  # A4
    section.page_width = Cm(21)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

    # === 封面/标题区 ===
    title = doc.add_paragraph()
    title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    title_run = title.add_run('《人工智能导论》课程报告')
    title_run.font.name = '黑体'
    title_run.font.size = Pt(16)
    title_run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    title_run.bold = True

    doc.add_paragraph('\n')

    info = doc.add_paragraph()
    info.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
    info_run = info.add_run('学号：XXXXXXXXXX    姓名：XXX')
    info_run.font.name = '宋体'
    info_run.font.size = Pt(10.5)
    info_run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    doc.add_page_break()

    # === 摘要 ===
    add_heading(doc, '摘要', level=1)
    abstract_text = (
        '本报告基于"基于 OpenCV 的人脸模糊与匿名化处理"项目，总结人工智能课程的学习成果。'
        '项目使用深度学习 face detector 和 OpenCV 图像处理技术，实现了图像和视频中的人脸检测与匿名化处理。'
        '系统采用 Caffe SSD 深度学习模型进行人脸检测，通过高斯模糊和像素化两种算法实现人脸匿名化。'
        '报告详细阐述了项目的技术实现过程、遇到的问题及解决方案，并探讨了 AI 技术在隐私保护领域的应用前景。'
    )
    add_normal_paragraph(doc, abstract_text, indent=False)

    # === 关键词 ===
    keywords = doc.add_paragraph()
    keywords_run = keywords.add_run('关键词：人脸检测，OpenCV，深度学习，隐私保护，图像处理')
    keywords_run.font.name = '宋体'
    keywords_run.font.size = Pt(10.5)
    keywords_run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    keywords_run.bold = True

    # === 1 引言 ===
    add_heading(doc, '1 引言', level=1)

    add_heading(doc, '1.1 报告目的和意义', level=2)
    add_normal_paragraph(doc,
        '随着人工智能技术的快速发展，计算机视觉在图像识别、目标检测等领域取得了突破性进展。'
        '然而，人脸识别技术的普及也带来了隐私泄露的风险。本报告旨在通过实践项目，深入理解 AI 技术在隐私保护领域的应用，'
        '掌握深度学习模型部署和图像处理的核心技术。'
    )

    add_heading(doc, '1.2 课程背景', level=2)
    add_normal_paragraph(doc,
        '本课程为计算机科学与技术专业必修课程，学分 3 分，授课 48 学时。课程内容涵盖机器学习基础、深度学习框架、计算机视觉应用等核心知识模块。'
    )

    add_heading(doc, '1.3 报告目标', level=2)
    add_normal_paragraph(doc,
        '通过本项目的实践，达到以下目标：掌握 OpenCV 图像处理库的使用方法；理解深度学习目标检测模型的工作原理；'
        '实现完整的人脸检测与匿名化流水线；探讨 AI 技术在隐私保护领域的实际应用。'
    )

    # === 2 学习过程 ===
    add_heading(doc, '2 学习过程', level=1)

    add_heading(doc, '2.1 项目概述', level=2)
    add_normal_paragraph(doc,
        '本项目"Blur-and-anonymize-faces-with-OpenCV-and-Python"是一个基于 Python 和 OpenCV 的人脸匿名化处理系统，'
        '主要功能包括：静态图像中的人脸检测与模糊处理；实时视频流中的人脸追踪与匿名化；'
        '支持高斯模糊和像素化两种 anonymization 算法；基于 PyQt6 的图形用户界面。'
    )

    add_heading(doc, '2.2 技术架构', level=2)
    add_normal_paragraph(doc,
        '项目采用模块化设计，核心架构包括：opencv-face-blurring 目录包含 blur_face.py（图像人脸模糊主程序）、'
        'blur_face_video.py（视频人脸模糊主程序）、pyimagesearch/face_blurring.py（人脸模糊算法模块）、'
        'face_blur_gui/（GUI 应用程序，包含核心处理模块和界面组件）。'
    )

    add_heading(doc, '2.3 核心算法实现', level=2)

    add_heading(doc, '2.3.1 人脸检测模块', level=3)
    add_normal_paragraph(doc,
        '人脸检测模块采用 Caffe 框架训练的 SSD（Single Shot MultiBox Detector）深度学习模型。'
        '核心实现位于 face_detector.py，使用 OpenCV DNN 模块加载 Caffe 模型进行人脸检测。'
    )
    add_normal_paragraph(doc,
        '人脸检测流程分为四个步骤：(1) 图像预处理：将输入图像转换为网络输入的 blob 格式，进行均值减除；'
        '(2) 前向传播：通过深度神经网络进行特征提取和分类；(3) 结果解析：解析网络输出，获取人脸边界框坐标；'
        '(4) 阈值过滤：过滤置信度低于阈值的人脸检测结果。'
    )

    add_heading(doc, '2.3.2 人脸模糊算法', level=3)
    add_normal_paragraph(doc,
        '人脸模糊模块实现了两种 anonymization 算法，位于 face_blurring.py。'
    )
    add_normal_paragraph(doc,
        '(a) 高斯模糊算法：通过二维高斯函数生成卷积核，对图像进行平滑处理。卷积核尺寸由 factor 参数动态调整，'
        'factor 越大模糊效果越明显。OpenCV 的 GaussianBlur 函数要求卷积核尺寸必须为奇数。'
    )
    add_normal_paragraph(doc,
        '(b) 像素化算法：将人脸区域划分为 N×N 个 block，对每个 block 计算平均 RGB 值并填充，产生马赛克效果。'
        '这种像素化类型的人脸模糊通常更美观，是新闻报道中常用的方式。'
    )

    add_heading(doc, '2.4 遇到的问题及解决方法', level=2)
    add_normal_paragraph(doc,
        '问题 1：卷积核尺寸必须为奇数。解决方法：在计算卷积核尺寸后，检查奇偶性，若为偶数则减 1。'
    )
    add_normal_paragraph(doc,
        '问题 2：视频流中人脸检测闪烁。解决方法：采用帧间跟踪策略，当当前帧未检测到人脸时，使用上一帧的边界框位置。'
    )
    add_normal_paragraph(doc,
        '问题 3：多人脸场景下实时处理帧率下降。解决方法：将输入帧 resize 至最大宽度 400 像素减少计算量；'
        '使用 VideoStream 进行多线程帧读取；仅在关键帧运行人脸检测，中间帧使用跟踪器。'
    )

    # === 3 知识总结 ===
    add_heading(doc, '3 知识总结', level=1)

    add_heading(doc, '3.1 深度学习目标检测', level=2)
    add_normal_paragraph(doc,
        '本项目使用的 SSD 模型是一种单阶段目标检测算法，特点包括：多尺度特征图，在不同尺度的特征图上进行预测，'
        '适应不同大小的目标；默认框机制，预设不同宽高比的候选框，简化回归问题；端到端训练，无需候选区域生成，推理速度快。'
    )

    add_heading(doc, '3.2 OpenCV 图像处理技术', level=2)
    add_normal_paragraph(doc,
        '通过本项目掌握了以下 OpenCV 核心技术：图像 blob 转换（cv2.dnn.blobFromImage() 用于深度学习模型输入预处理）；'
        '高斯滤波（cv2.GaussianBlur() 实现图像平滑）；ROI 提取（NumPy 数组切片进行感兴趣区域提取）；'
        '视频流处理（cv2.VideoCapture() 和 VideoStream 多线程读取）。'
    )

    add_heading(doc, '3.3 软件工程实践', level=2)
    add_normal_paragraph(doc,
        '项目采用模块化、面向对象的设计方法：高内聚低耦合，检测、处理、界面模块独立封装；'
        '使用 Python type hints 提高代码可读性；异常处理，文件不存在时抛出 FileNotFoundError。'
    )

    # === 4 AI+ 专业应用场景探讨 ===
    add_heading(doc, '4 AI+ 专业应用场景探讨', level=1)

    add_heading(doc, '4.1 AI 技术在隐私保护领域的应用', level=2)
    add_normal_paragraph(doc,
        '随着《个人信息保护法》的实施，隐私保护技术需求日益增长。AI 技术在隐私保护领域的应用包括：'
        '人脸匿名化（街景图像中行人面部模糊、监控视频中人脸脱敏处理、医疗影像中患者身份隐藏）；'
        '敏感信息检测与遮蔽（文档中身份证号、电话号码自动识别与遮蔽、车牌号码检测与模糊）。'
    )

    add_heading(doc, '4.2 技术挑战与发展趋势', level=2)
    add_normal_paragraph(doc,
        '实时性要求：边缘设备部署需要模型轻量化，如使用 MobileNet、ShuffleNet 等轻量级骨干网络。'
        '检测精度：小目标检测、遮挡人脸检测仍是技术难点，需要改进模型结构和损失函数。'
        '可逆匿名化：研究机构正在探索"可逆人脸匿名化"技术，授权用户可恢复原始人脸信息。'
        '多模态融合：结合 RGB、深度、红外等多模态数据，提高复杂场景下的检测鲁棒性。'
    )

    add_heading(doc, '4.3 个人思考与规划', level=2)
    add_normal_paragraph(doc,
        '通过本次项目实践，我深刻认识到 AI 技术在社会治理中的双重作用。作为计算机专业学生，我将继续深入学习以下方向：'
        '目标检测算法优化（Transformer 在视觉中的应用）；模型压缩与边缘部署；隐私计算与联邦学习；AI 伦理与负责任的技术开发。'
    )

    # === 5 结论 ===
    add_heading(doc, '5 结论', level=1)
    add_normal_paragraph(doc,
        '本课程通过理论教学与实践项目相结合的方式，使我系统掌握了人工智能和计算机视觉的核心技术。'
        '通过"人脸模糊与匿名化"项目的开发，我不仅学会了 OpenCV、深度学习模型部署等实用技术，'
        '更重要的是理解了 AI 技术应用的边界和社会责任。在未来的学习中，我将继续关注 AI 技术前沿发展，'
        '将所学知识应用于解决实际问题，同时秉持技术向善的理念，为构建安全、可信的 AI 系统贡献力量。'
    )

    # === 参考文献 ===
    add_heading(doc, '参考文献', level=1)
    refs = [
        '[1] Wei Liu, Dragomir Anguelov, et al. SSD: Single Shot MultiBox Detector[C]. ECCV, 2016.',
        '[2] Adrian Kaehler, Gary Bradski. Learning OpenCV 4[M]. O\'Reilly Media, 2020.',
        '[3] 冈萨雷斯。数字图像处理（第四版）[M]. 北京：电子工业出版社，2020.',
        '[4] Goodfellow I, Bengio Y, Courville A. Deep Learning[M]. MIT Press, 2016.',
        '[5] 中华人民共和国个人信息保护法 [Z]. 2021.'
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.first_line_indent = Cm(-0.74)
        p.paragraph_format.left_indent = Cm(0.74)
        for run in p.runs:
            run.font.size = Pt(9)
            run.font.name = '宋体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # === 附录 ===
    doc.add_page_break()
    add_heading(doc, '附录', level=1)

    add_heading(doc, '附录 A：核心源代码', level=2)
    add_heading(doc, 'A.1 人脸检测模块 (face_detector.py)', level=3)
    code1 = '''class FaceDetector:
    """基于 OpenCV DNN 的深度学习人脸检测器"""
    def __init__(self, model_path: str, confidence: float = 0.5):
        prototxt_path = os.path.join(model_path, "deploy.prototxt")
        weights_path = os.path.join(model_path, "res10_300x300_ssd_iter_140000.caffemodel")
        self.net = cv2.dnn.readNet(prototxt_path, weights_path)

    def detect(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        (h, w) = image.shape[:2]
        blob = cv2.dnn.blobFromImage(image, 1.0, (300, 300), (104.0, 177.0, 123.0))
        self.net.setInput(blob)
        detections = self.net.forward()
        faces = []
        for i in range(0, detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > self.confidence:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (startX, startY, endX, endY) = box.astype("int")
                faces.append((startX, startY, endX, endY))
        return faces'''
    add_code_block(doc, code1)

    add_heading(doc, 'A.2 人脸模糊算法 (face_blurring.py)', level=3)
    code2 = '''# 高斯模糊算法
def anonymize_face_simple(image, factor=3.0):
    (h, w) = image.shape[:2]
    kW = int(w / factor)
    kH = int(h / factor)
    if kW % 2 == 0: kW -= 1
    if kH % 2 == 0: kH -= 1
    return cv2.GaussianBlur(image, (kW, kH), 0)

# 像素化算法
def anonymize_face_pixelate(image, blocks=3):
    (h, w) = image.shape[:2]
    xSteps = np.linspace(0, w, blocks + 1, dtype="int")
    ySteps = np.linspace(0, h, blocks + 1, dtype="int")
    for i in range(1, len(ySteps)):
        for j in range(1, len(xSteps)):
            startX, startY = xSteps[j-1], ySteps[i-1]
            endX, endY = xSteps[j], ySteps[i]
            roi = image[startY:endY, startX:endX]
            (B, G, R) = [int(x) for x in cv2.mean(roi)[:3]]
            cv2.rectangle(image, (startX, startY), (endX, endY), (B, G, R), -1)
    return image'''
    add_code_block(doc, code2)

    add_heading(doc, 'A.3 图像处理器 (image_processor.py)', level=3)
    code3 = '''class ImageProcessor:
    def __init__(self, detector: FaceDetector):
        self.detector = detector

    def process_array(self, image, method="simple", factor=3.0, blocks=20):
        result = image.copy()
        faces = self.detector.detect(image)
        for (startX, startY, endX, endY) in faces:
            face = result[startY:endY, startX:endX]
            if method == "simple":
                face = anonymize_face_simple(face, factor)
            else:
                face = anonymize_face_pixelate(face, blocks)
            result[startY:endY, startX:endX] = face
        return result'''
    add_code_block(doc, code3)

    doc.add_page_break()
    add_heading(doc, '附录 B：算法流程图', level=2)
    add_heading(doc, 'B.1 人脸匿名化处理流程', level=3)
    flow_chart = '''输入图像/视频帧
    │
    ▼
┌─────────────────────────────────┐
│  Step 1: 人脸检测                │
│  - 图像预处理：blob 转换，均值减除  │
│  - 前向传播：通过 Caffe SSD 网络   │
│  - 结果解析：获取边界框坐标       │
│  - 阈值过滤：confidence > 0.5    │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│  Step 2: 提取人脸 ROI            │
│  - face = image[startY:endY,    │
│             startX:endX]        │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│  Step 3: 应用模糊算法            │
│  ┌─────────┐    ┌─────────┐    │
│  │高斯模糊  │ OR │像素化   │    │
│  └─────────┘    └─────────┘    │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│  Step 4: 替换原图                │
│  - image[startY:endY,           │
│          startX:endX] = blurred │
└─────────────────────────────────┘
    │
    ▼
输出匿名化图像'''
    add_code_block(doc, flow_chart)

    doc.add_page_break()
    add_heading(doc, '附录 C：依赖环境配置', level=2)

    add_heading(doc, 'C.1 Python 环境要求', level=3)
    add_normal_paragraph(doc, 'Python 版本：3.8 或更高；操作系统：Windows 10/11, macOS, Linux')

    add_heading(doc, 'C.2 依赖包清单', level=3)
    reqs = '''numpy>=1.21.0
opencv-contrib-python>=4.5.0
imutils>=0.5.4
PyQt6>=6.0.0'''
    add_code_block(doc, reqs)

    add_heading(doc, 'C.3 环境安装步骤', level=3)
    install_steps = '''# 1. 创建虚拟环境
python -m venv .venv

# 2. 激活虚拟环境 (Windows)
.venv\\Scripts\\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 运行 GUI 应用
cd opencv-face-blurring
python main.py

# 5. 命令行运行图片处理
python blur_face.py --image examples/adrian.jpg --face face_detector --method simple'''
    add_code_block(doc, install_steps)

    doc.add_page_break()
    add_heading(doc, '附录 D：命令行参数说明', level=2)

    add_heading(doc, 'D.1 图片处理参数 (blur_face.py)', level=3)
    add_normal_paragraph(doc,
        '--image (-i): 必填，输入图片路径；--face (-f): 必填，人脸检测模型目录；'
        '--method (-m): 默认 simple，模糊方式 simple/pixelated；'
        '--blocks (-b): 默认 20，像素化块数；--confidence (-c): 默认 0.5，检测置信度阈值')

    add_heading(doc, 'D.2 使用示例', level=3)
    examples = '''# 高斯模糊处理图片
python blur_face.py -i photo.jpg -f face_detector -m simple

# 像素化处理图片
python blur_face.py -i group.jpg -f face_detector -m pixelated -b 15

# 实时摄像头人脸模糊
python blur_face_video.py -f face_detector -m simple -c 0.6'''
    add_code_block(doc, examples)

    # 保存文档
    doc.save('课程报告.docx')
    print('课程报告.docx 已生成！')

if __name__ == '__main__':
    generate_report()
