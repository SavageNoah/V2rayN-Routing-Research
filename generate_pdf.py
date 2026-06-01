"""
高级PDF生成器 - 现代IDE风格
浅色背景，语法高亮，零黑框
"""
import re
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus.flowables import HRFlowable

# ============== 字体注册 ==============
FONT_NAME = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
CODE_FONT = "Courier"

for path, idx, name in [
    ("C:/Windows/Fonts/msyh.ttc", 0, "MicrosoftYaHei"),
    ("C:/Windows/Fonts/msyhbd.ttc", 0, "MicrosoftYaHeiBold"),
    ("C:/Windows/Fonts/simhei.ttf", 0, "SimHei"),
    ("C:/Windows/Fonts/consola.ttf", 0, "Consolas"),
]:
    if os.path.exists(path):
        try:
            pdfmetrics.registerFont(TTFont(name, path, subfontIndex=idx))
            if "yahei" in name.lower() or "simhei" in name.lower():
                FONT_NAME = name
                FONT_BOLD = name
            elif "consola" in name.lower():
                CODE_FONT = name
        except:
            pass

# ============== 配色 - 使用hex字符串 ==============
C_BG_CODE = "#FAFAFA"
C_BORDER = "#E8E8E8"
C_HEADER_BG = "#F5F5F5"
C_TEXT = "#24292E"
C_TEXT_DIM = "#6E7781"
C_KEYWORD = "#A626A4"
C_STRING = "#50A14F"
C_NUMBER = "#986801"
C_COMMENT = "#A0A1A7"
C_FUNCTION = "#4078F2"

# ============== 样式 ==============
code_inner_style = ParagraphStyle('CodeInner', fontName=CODE_FONT, fontSize=8, leading=13,
    textColor=colors.HexColor(C_TEXT), alignment=TA_LEFT, spaceBefore=0, spaceAfter=0)

title_style = ParagraphStyle('Title', fontName=FONT_BOLD, fontSize=24, leading=32,
    textColor=colors.HexColor(C_TEXT), alignment=TA_CENTER, spaceAfter=8)
meta_style = ParagraphStyle('Meta', fontName=FONT_NAME, fontSize=10, leading=16,
    textColor=colors.HexColor(C_TEXT_DIM), alignment=TA_CENTER, spaceAfter=24)
h1_style = ParagraphStyle('H1', fontName=FONT_BOLD, fontSize=18, leading=24,
    textColor=colors.HexColor(C_TEXT), spaceBefore=28, spaceAfter=14)
h2_style = ParagraphStyle('H2', fontName=FONT_BOLD, fontSize=15, leading=20,
    textColor=colors.HexColor(C_TEXT), spaceBefore=22, spaceAfter=12)
h3_style = ParagraphStyle('H3', fontName=FONT_BOLD, fontSize=13, leading=18,
    textColor=colors.HexColor(C_TEXT), spaceBefore=16, spaceAfter=10)
h4_style = ParagraphStyle('H4', fontName=FONT_BOLD, fontSize=11, leading=16,
    textColor=colors.HexColor(C_TEXT), spaceBefore=14, spaceAfter=8)
body_style = ParagraphStyle('Body', fontName=FONT_NAME, fontSize=10.5, leading=17,
    textColor=colors.HexColor(C_TEXT), alignment=TA_JUSTIFY, spaceAfter=5, spaceBefore=2)
quote_style = ParagraphStyle('Quote', fontName=FONT_NAME, fontSize=10, leading=16,
    textColor=colors.HexColor(C_TEXT_DIM), leftIndent=16, rightIndent=8, spaceBefore=8, spaceAfter=8)

def escape_xml(text):
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def highlight_json_line(line):
    """JSON单行语法高亮 - 正确处理字符串和注释"""
    C_KEYWORD = "#A626A4"
    C_STRING = "#50A14F"
    C_NUMBER = "#986801"
    C_COMMENT = "#A0A1A7"

    result = []
    i = 0
    in_string = False
    string_start = 0

    while i < len(line):
        char = line[i]

        # 检查 // 注释（不在字符串中时）
        if not in_string and i + 1 < len(line) and line[i:i+2] == '//':
            comment = line[i:]
            result.append(f'<font color="{C_COMMENT}">{escape_xml(comment)}</font>')
            break

        if char == '"' and (i == 0 or line[i-1] != '\\'):
            if not in_string:
                in_string = True
                string_start = i
            else:
                string_content = line[string_start:i+1]
                result.append(f'<font color="{C_STRING}">{escape_xml(string_content)}</font>')
                in_string = False
                i += 1
                continue

        if in_string:
            i += 1
            continue

        for kw in ['true', 'false', 'null']:
            if line[i:i+len(kw)] == kw:
                if i + len(kw) >= len(line) or not line[i+len(kw)].isalnum():
                    result.append(f'<font color="{C_KEYWORD}"><b>{kw}</b></font>')
                    i += len(kw)
                    break
        else:
            if char.isdigit() or (char == '-' and i + 1 < len(line) and line[i+1].isdigit()):
                num_match = re.match(r'-?\d+(?:\.\d+)?', line[i:])
                if num_match:
                    result.append(f'<font color="{C_NUMBER}">{num_match.group()}</font>')
                    i += num_match.end()
                    continue

            if char in '{}[]:,':
                result.append(f'<font color="{C_KEYWORD}">{char}</font>')
                i += 1
                continue

            result.append(escape_xml(char))
            i += 1

    return ''.join(result)

def highlight_generic_line(line):
    """通用代码高亮 - 先处理字符串避免嵌套"""
    C_KEYWORD = "#A626A4"
    C_STRING = "#50A14F"
    C_NUMBER = "#986801"
    C_COMMENT = "#A0A1A7"

    # 先处理 # 注释
    if line.strip().startswith('#'):
        return f'<font color="{C_COMMENT}">{escape_xml(line)}</font>'

    # 检查 // 注释
    comment_pos = line.find('//')
    if comment_pos >= 0:
        before = line[:comment_pos]
        comment = line[comment_pos:]
        before_escaped = escape_xml(before)
        comment_escaped = escape_xml(comment)
        return f'{before_escaped}<font color="{C_COMMENT}">{comment_escaped}</font>'

    # 先转义
    result = escape_xml(line)

    # 先处理字符串（必须在关键字之前，避免 HTML 中的引号被匹配）
    result = re.sub(r'&quot;([^&]*)&quot;', rf'<font color="{C_STRING}">&quot;\1&quot;</font>', result)

    # 关键字
    keywords = ['true', 'false', 'null', 'function', 'const', 'let', 'var', 'if', 'else',
                'return', 'import', 'export', 'from', 'class', 'new', 'async', 'await']
    for kw in keywords:
        result = re.sub(rf'\b({kw})\b', rf'<font color="{C_KEYWORD}"><b>\1</b></font>', result)

    # 数字
    result = re.sub(r'\b(\d+)\b', rf'<font color="{C_NUMBER}">\1</font>', result)

    return result

def create_code_block(code_lines):
    """创建代码块"""
    is_json = any('{' in line or '"' in line for line in code_lines[:5])

    processed_cells = []
    for line_num, line in enumerate(code_lines):
        try:
            # 统一使用字符级高亮
            highlighted = highlight_json_line(line)
            if not highlighted.strip():
                highlighted = " "
            processed_cells.append([Paragraph(highlighted, code_inner_style)])
        except Exception as e:
            print(f"[WARN] Line {line_num} failed: {str(e)}")
            content_repr = repr(line[:80]) if len(line) > 80 else repr(line)
            print(f"  Content: {content_repr.encode('ascii', 'replace').decode('ascii')}")
            fallback_text = escape_xml(line) if line.strip() else " "
            processed_cells.append([Paragraph(fallback_text, code_inner_style)])

    t = Table(processed_cells, colWidths=[A4[0] - 50*mm])
    t.setStyle(TableStyle([
        ('FONTNAME', (0,0), (-1,-1), CODE_FONT),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(C_BG_CODE)),
    ]))

    return KeepTogether([Spacer(1, 8), t, Spacer(1, 8)])

def parse_markdown(md_content):
    story = []
    lines = md_content.split('\n')
    i = 0
    in_code_block = False
    code_lines = []
    in_table = False
    table_rows = []

    # 提取标题和元数据
    title = "V2rayN 路由规则深度研究报告"
    meta = []
    for line in lines[:30]:
        s = line.strip()
        if s.startswith('# ') and '目录' not in s and 'V2rayN' in s:
            title = s[2:].strip()
        elif s.startswith('> 作者：'):
            meta.append(s[4:].strip())
        elif s.startswith('> 日期：'):
            meta.append(s[4:].strip())
        elif s.startswith('> 版本：'):
            meta.append(s[4:].strip())

    story.append(Spacer(1, 20*mm))
    story.append(Paragraph(title, title_style))
    if meta:
        story.append(Paragraph(' | '.join(meta), meta_style))
    story.append(HRFlowable(width="80%", thickness=1, color=colors.HexColor(C_BORDER), spaceBefore=15, spaceAfter=25))

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 代码块
        if stripped.startswith('```'):
            if in_code_block:
                if code_lines:
                    story.append(create_code_block(code_lines))
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # 表格
        if stripped.startswith('|'):
            if not in_table:
                in_table = True
                table_rows = []
            if re.match(r'^\|?\s*:?-+:?\s*\|', stripped):
                i += 1
                continue
            cells = [c.strip() for c in stripped.split('|')]
            cells = [c for c in cells if c]
            if cells:
                processed_cells = []
                for cell in cells:
                    processed = re.sub(r'`([^`]+)`',
                        f'<font face="{CODE_FONT}" color="#E83E8C" size="8">\\1</font>',
                        escape_xml(cell))
                    processed_cells.append(processed)
                table_rows.append(processed_cells)
            i += 1
            continue

        # 渲染表格
        if in_table:
            if table_rows:
                col_widths = []
                num_cols = len(table_rows[0])
                page_width = A4[0] - 36*mm
                avg_width = page_width / num_cols
                col_widths = [avg_width] * num_cols

                t = Table(table_rows, colWidths=col_widths, repeatRows=1)
                t.setStyle(TableStyle([
                    ('FONTNAME', (0,0), (-1,-1), FONT_NAME),
                    ('FONTSIZE', (0,0), (-1,-1), 9),
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                    ('TOPPADDING', (0,0), (-1,-1), 10),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 10),
                    ('LEFTPADDING', (0,0), (-1,-1), 12),
                    ('RIGHTPADDING', (0,0), (-1,-1), 12),
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor(C_HEADER_BG)),
                    ('FONTNAME', (0,0), (-1,0), FONT_BOLD),
                    ('FONTSIZE', (0,0), (-1,0), 9),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor(C_TEXT)),
                    ('LINEBELOW', (0,0), (-1,0), 1, colors.HexColor(C_BORDER)),
                    ('LINEBELOW', (0,1), (-1,-2), 0.5, colors.HexColor(C_BORDER)),
                    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor(C_BG_CODE)]),
                ]))
                story.append(t)
                story.append(Spacer(1, 10))
            table_rows = []
            in_table = False

        # 空行
        if not stripped:
            story.append(Spacer(1, 3))
            i += 1
            continue

        # 分隔线
        if stripped == '---':
            story.append(HRFlowable(width="100%", thickness=0.5, lineCap='round',
                                     color=colors.HexColor(C_BORDER), spaceBefore=10, spaceAfter=10))
            i += 1
            continue

        # 标题
        if stripped.startswith('# ') and not stripped.startswith('##'):
            text = stripped[2:].strip()
            if text != title and '目录' not in text:
                story.append(Paragraph(escape_xml(text), h1_style))
        elif stripped.startswith('## '):
            story.append(Paragraph(escape_xml(stripped[3:].strip()), h2_style))
        elif stripped.startswith('### '):
            story.append(Paragraph(escape_xml(stripped[4:].strip()), h3_style))
        elif stripped.startswith('#### '):
            story.append(Paragraph(escape_xml(stripped[5:].strip()), h4_style))
        elif stripped.startswith('> '):
            quote_text = stripped[2:].strip()
            quote_text = re.sub(r'^[\U0001F300-\U0001F9FF]+\s+', '', quote_text)
            story.append(Paragraph(f'<i>{escape_xml(quote_text)}</i>', quote_style))
        elif stripped.startswith('- ') or stripped.startswith('* '):
            text = stripped[2:].strip()
            text = re.sub(r'^[\U0001F300-\U0001F9FF]+\s+', '', text)
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\\1</b>', escape_xml(text))
            text = re.sub(r'`([^`]+)`',
                f'<font face="{CODE_FONT}" color="#E83E8C" size="8">\\1</font>', text)
            story.append(Paragraph(f'  • {text}', body_style))
        elif re.match(r'^\d+\.\s', stripped):
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\\1</b>', escape_xml(stripped))
            text = re.sub(r'`([^`]+)`',
                f'<font face="{CODE_FONT}" color="#E83E8C" size="8">\\1</font>', text)
            story.append(Paragraph(f'  {text}', body_style))
        elif stripped.startswith('OK') or stripped.startswith('OK'):
            text = re.sub(r'^[\U0001F300-\U0001F9FF]+\s+', '', stripped)
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\\1</b>', escape_xml(text))
            story.append(Paragraph(f'  • {text}', body_style))
        else:
            text = re.sub(r'\*\*(.+?)\*\*', r'<b>\\1</b>', escape_xml(stripped))
            text = re.sub(r'`([^`]+)`',
                f'<font face="{CODE_FONT}" color="#E83E8C" size="8">\\1</font>', text)
            text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)',
                r'<link href="\\2"><font color="#0969DA"><u>\\1</u></font></link>', text)
            story.append(Paragraph(text, body_style))

        i += 1

    return story

def generate_pdf(md_file, pdf_file):
    with open(md_file, 'r', encoding='utf-8') as f:
        md_content = f.read()

    story = parse_markdown(md_content)

    doc = SimpleDocTemplate(pdf_file, pagesize=A4,
        topMargin=20*mm, bottomMargin=15*mm, leftMargin=18*mm, rightMargin=15*mm)
    doc.build(story)
    print(f"[OK] PDF: {pdf_file}")
    print(f"Size: {os.path.getsize(pdf_file) / 1024:.1f} KB")

if __name__ == '__main__':
    # TUN 模式指南 PDF
    md_file = "D:/Claude code/Investment/V2rayN-Routing-Research-20260524/v2rayn_tun_routing_guide.md"
    pdf_file = "D:/Claude code/Investment/V2rayN-Routing-Research-20260524/v2rayn_tun_routing_guide.pdf"
    generate_pdf(md_file, pdf_file)
