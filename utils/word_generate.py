from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os


def generate_dynamic_report(
        template_path: str,
        output_path: str,
        replacements: dict,
        default_image_width: Cm = Cm(16),
        default_alignment=WD_ALIGN_PARAGRAPH.CENTER
) -> str:
    """
    通用 Word 报告生成函数，支持文本变量和图片占位符的混合替换。

    参数:
        template_path (str): 模板文件路径
        output_path (str): 输出文件路径
        replacements (dict): 替换规则字典
            格式: { "占位符字符串": 替换内容 }
            - 如果替换内容是字符串/数字: 执行文本替换
            - 如果替换内容是字典: 执行图片替换
              字典格式: {"type": "image", "path": "图片路径", "width": Cm(10)} (width可选)
        default_image_width (Cm): 图片默认宽度（如果字典中未指定）
        default_alignment: 图片段落默认对齐方式
    """

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"模板文件未找到: {template_path}")

    doc = Document(template_path)
    stats = {"text_replacements": 0, "image_replacements": 0}

    def process_paragraph(paragraph):
        """处理单个段落的替换逻辑"""
        full_text = paragraph.text
        found_any = False

        # 检查所有定义的占位符
        for placeholder, content in replacements.items():
            if placeholder not in full_text:
                continue

            found_any = True

            # --- 情况 A: 文本替换 ---
            if isinstance(content, str) or isinstance(content, (int, float)):
                # 简单的文本替换 (注意：这可能会破坏原有的样式，仅替换纯文本内容)
                # 为了保留部分样式，通常建议占位符独立成段或独立成run，这里采用全量替换文本
                paragraph.text = full_text.replace(str(placeholder), str(content))
                stats["text_replacements"] += 1
                # 更新 full_text 以防同一个段落有多个不同占位符
                full_text = paragraph.text

                # --- 情况 B: 图片替换 ---
            elif isinstance(content, dict) and content.get("type") == "image":
                if placeholder not in paragraph.text:
                    continue

                img_path = content.get("path")
                if not img_path or not os.path.exists(img_path):
                    raise FileNotFoundError(f"图片未找到: {img_path} (对应占位符: {placeholder})")

                img_width = content.get("width", default_image_width)

                # 1. 清除占位符文本
                # 策略：将包含占位符的整个段落文本清空，然后插入图片
                # 如果占位符只是句子的一部分，这种简单策略可能会误删周围文字。
                # 进阶策略需要操作 runs，但为了稳定性，这里假设占位符通常独立存在或用户接受清空该行。
                # 改进：只移除占位符字符串，保留其他文字
                current_text = paragraph.text
                if placeholder in current_text:
                    # 如果占位符前后有文字，保留文字，只在占位符位置插入图片比较困难（因为图片必须依附于run）
                    # 常见做法：如果行内混排，将占位符替换为空，然后在该位置插入图片run
                    # 但 python-docx 很难精准定位到“字符级”插入图片而不影响其他runs的样式。
                    # 这里采用最稳健的方式：如果整段只有占位符，清空；如果有其他字，尝试替换文本为空并追加图片。

                    # 简单处理：替换文本中的占位符为空
                    paragraph.text = current_text.replace(placeholder, "")

                    # 插入图片
                    run = paragraph.add_run()
                    run.add_picture(img_path, width=img_width)

                    # 设置对齐
                    paragraph.alignment = default_alignment

                    stats["image_replacements"] += 1

        return found_any

    # 1. 处理正文段落
    for paragraph in doc.paragraphs:
        process_paragraph(paragraph)

    # 2. 处理表格单元格
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    process_paragraph(paragraph)

    # 保存
    doc.save(output_path)
    print(f"✅ 报告生成完成: {output_path}")
    print(f"   - 文本替换次数: {stats['text_replacements']}")
    print(f"   - 图片插入次数: {stats['image_replacements']}")
    return output_path


# ====================== 使用示例 ======================
if __name__ == "__main__":
    # 1. 定义替换规则
    # 键是 Word 里的占位符，值是替换内容
    my_replacements = {
        # --- 文本变量 ---
        "{{report_title}}": "2026年度第一季度信号分析报告",
        "{{analyst_name}}": "张三",
        "{{date_today}}": "2026-03-17",
        "{{summary_text}}": "本季度信号整体平稳，但在第三周出现异常波动，详见下图。",

        # --- 图片变量 ---
        # 格式: {"type": "image", "path": "路径", "width": 宽度(可选)}
        "{{signal_image}}": {
            "type": "image",
            "path": "./docx/images/1.png",
            "width": Cm(15)
        },
        "{{trend_chart}}": {
            "type": "image",
            "path": "./docx/images/trend.jpg",
            "width": Cm(12)
        }
    }

    try:
        generate_dynamic_report(
            template_path="../模版.docx",
            output_path="../生成报告_通用版.docx",
            replacements=my_replacements,
            default_image_width=Cm(14)  # 如果图片配置里没写width，用这个默认值
        )
    except Exception as e:
        print(f"❌ 发生错误: {e}")
