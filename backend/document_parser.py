from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional
from markdown import markdown
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pptx import Presentation


@dataclass
class Section:
    level: int = 1
    title: str = ""
    content: str = ""
    order: int = 0
    subsections: List['Section'] = field(default_factory=list)


@dataclass
class DocumentStructure:
    title: str = ""
    sections: List[Section] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


class DocumentParser:
    def __init__(self):
        self.supported_extensions = ['.txt', '.md', '.docx', '.pptx', '.html']

    def parse(self, file_path: str) -> DocumentStructure:
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext not in self.supported_extensions:
            raise ValueError(f"不支持的文件格式: {ext}")

        parser_method = {
            '.txt': self._parse_txt,
            '.md': self._parse_md,
            '.docx': self._parse_docx,
            '.pptx': self._parse_pptx,
            '.html': self._parse_html
        }.get(ext)

        if not parser_method:
            raise ValueError(f"未实现的解析器: {ext}")

        return parser_method(str(path))

    def _parse_txt(self, file_path: str) -> DocumentStructure:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        sections = []
        lines = content.split('\n')
        current_section = Section(level=1, title="正文", content="", order=0)
        order = 0

        for line in lines:
            stripped = line.strip()
            if stripped.startswith('#'):
                if current_section.content.strip():
                    sections.append(current_section)
                    order += 1
                level = stripped.count('#')
                title = stripped.lstrip('#').strip()
                current_section = Section(level=level, title=title, content="", order=order)
            else:
                current_section.content += line + '\n'

        if current_section.content.strip() or current_section.title != "正文":
            sections.append(current_section)

        return DocumentStructure(
            title=sections[0].title if sections else "未命名文档",
            sections=sections,
            metadata={"file_type": "txt"}
        )

    def _parse_md(self, file_path: str) -> DocumentStructure:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        html = markdown(content)
        soup = BeautifulSoup(html, 'html.parser')

        sections = []
        order = 0
        current_hierarchy = []

        for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'ul', 'ol', 'table', 'pre']):
            if element.name.startswith('h'):
                level = int(element.name[1])
                title = element.get_text().strip()

                while current_hierarchy and current_hierarchy[-1].level >= level:
                    current_hierarchy.pop()

                new_section = Section(level=level, title=title, content="", order=order)
                order += 1

                if current_hierarchy:
                    current_hierarchy[-1].subsections.append(new_section)
                else:
                    sections.append(new_section)

                current_hierarchy.append(new_section)

            elif current_hierarchy:
                text = element.get_text().strip()
                if text:
                    current_hierarchy[-1].content += text + '\n\n'

        title = sections[0].title if sections else "未命名文档"
        return DocumentStructure(
            title=title,
            sections=sections,
            metadata={"file_type": "md"}
        )

    def _parse_docx(self, file_path: str) -> DocumentStructure:
        doc = DocxDocument(file_path)

        sections = []
        order = 0
        current_section = Section(level=1, title="正文", content="", order=0)

        for element in doc.element.body:
            tag_name = element.tagName if hasattr(element, 'tagName') else str(element.tag)

            if 'heading' in tag_name.lower():
                level = int(tag_name.replace('heading', '')) if tag_name.replace('heading', '').isdigit() else 1

                if current_section.content.strip():
                    sections.append(current_section)
                    order += 1

                title = ""
                for child in element.iter():
                    if child.text:
                        title += child.text
                title = title.strip()

                current_section = Section(level=level, title=title, content="", order=order)

            else:
                for paragraph in doc.paragraphs:
                    if paragraph.style.name.startswith('Heading'):
                        continue
                    text = paragraph.text.strip()
                    if text:
                        current_section.content += text + '\n'

        if current_section.content.strip() or current_section.title != "正文":
            sections.append(current_section)

        title = sections[0].title if sections else "未命名文档"
        return DocumentStructure(
            title=title,
            sections=sections,
            metadata={"file_type": "docx"}
        )

    def _parse_pptx(self, file_path: str) -> DocumentStructure:
        prs = Presentation(file_path)

        sections = []
        order = 0

        for i, slide in enumerate(prs.slides):
            title_text = ""
            content_text = ""
            chart_descriptions = []
            image_descriptions = []
            table_descriptions = []
            speaker_notes = ""

            has_title_layout = any(layout.name == 'Title Slide' for layout in prs.slide_layouts)
            
            for shape in slide.shapes:
                if shape.has_text_frame:
                    text = shape.text.strip()
                    if not text:
                        continue
                        
                    shape_type = self._get_shape_type(shape)
                    
                    if shape_type == "title":
                        if not title_text:
                            title_text = text
                        else:
                            content_text += f"**{text}**\n\n"
                    elif shape_type == "subtitle":
                        content_text += f"_{text}_\n\n"
                    elif shape_type == "body":
                        content_text += text + "\n\n"
                    elif shape_type == "content":
                        content_text += text + "\n\n"
                    else:
                        if i == 0 and not title_text:
                            title_text = text
                        else:
                            content_text += text + "\n\n"
                
                elif shape.has_chart:
                    chart = shape.chart
                    chart_title = chart.chart_title.text if chart.chart_title else ""
                    categories = []
                    series = []
                    
                    try:
                        for cat in chart.series[0].categories:
                            if cat:
                                categories.append(cat.label)
                    except:
                        pass
                    
                    try:
                        for ser in chart.series:
                            series.append(ser.name)
                    except:
                        pass
                    
                    desc = f"【图表】"
                    if chart_title:
                        desc += f"标题: {chart_title}；"
                    if categories:
                        desc += f"分类: {', '.join([str(c) for c in categories])}；"
                    if series:
                        desc += f"数据系列: {', '.join([str(s) for s in series])}"
                    
                    chart_descriptions.append(desc)
                
                elif shape.shape_type == 13:
                    image_descriptions.append("【图片】幻灯片中的图片内容")
                
                elif shape.has_table:
                    table = shape.table
                    num_rows = len(table.rows)
                    num_cols = len(table.columns) if table.rows else 0
                    
                    cells_content = []
                    for row_idx, row in enumerate(table.rows):
                        row_content = []
                        for col_idx, cell in enumerate(row.cells):
                            row_content.append(cell.text.strip()[:30] if cell.text.strip() else "")
                        cells_content.append(row_content)
                    
                    table_desc = f"【表格】{num_rows}行{num_cols}列\n"
                    table_desc += "| " + " | ".join(cells_content[0]) + " |\n" if cells_content else ""
                    table_desc += "|---" * num_cols + "|\n" if num_cols > 0 else ""
                    for row in cells_content[1:]:
                        table_desc += "| " + " | ".join(row) + " |\n"
                    
                    table_descriptions.append(table_desc)

            for note in slide.notes_slide.notes_text_frame.paragraphs:
                if note.text.strip():
                    speaker_notes += note.text.strip() + "\n"

            section_title = title_text if title_text else f"幻灯片 {i + 1}"
            
            full_content = ""
            if chart_descriptions:
                full_content += "\n".join(chart_descriptions) + "\n\n"
            if table_descriptions:
                full_content += "\n".join(table_descriptions) + "\n\n"
            if image_descriptions:
                full_content += "\n".join(image_descriptions) + "\n\n"
            full_content += content_text
            if speaker_notes:
                full_content += f"\n\n【演讲者备注】\n{speaker_notes}"

            section = Section(
                level=1,
                title=section_title,
                content=full_content.strip(),
                order=order
            )
            sections.append(section)
            order += 1

        return DocumentStructure(
            title=sections[0].title if sections else "未命名演示文稿",
            sections=sections,
            metadata={"file_type": "pptx"}
        )

    def _get_shape_type(self, shape):
        try:
            if shape.name.lower().startswith('title') or shape.name.lower().endswith('title'):
                return "title"
            elif shape.name.lower().startswith('subtitle') or shape.name.lower().endswith('subtitle'):
                return "subtitle"
            elif shape.name.lower().startswith('body') or shape.name.lower().endswith('body'):
                return "body"
            elif shape.name.lower().startswith('content') or shape.name.lower().endswith('content'):
                return "content"
            elif shape.name.lower().startswith('placeholder'):
                ph_type = shape.placeholder_format.type
                if ph_type == 1:
                    return "title"
                elif ph_type == 2:
                    return "body"
                elif ph_type == 3:
                    return "subtitle"
                elif ph_type == 4:
                    return "content"
        except:
            pass
        return "unknown"

    def _parse_html(self, file_path: str) -> DocumentStructure:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        for script in soup(['script', 'style']):
            script.decompose()

        title = soup.title.string.strip() if soup.title else "未命名网页"

        sections = []
        order = 0
        current_section = Section(level=1, title=title, content="", order=0)

        for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'ul', 'ol']):
            if element.name.startswith('h'):
                if current_section.content.strip():
                    sections.append(current_section)
                    order += 1

                level = int(element.name[1])
                section_title = element.get_text().strip()
                current_section = Section(level=level, title=section_title, content="", order=order)

            else:
                text = element.get_text().strip()
                if text:
                    current_section.content += text + '\n\n'

        if current_section.content.strip():
            sections.append(current_section)

        return DocumentStructure(
            title=title,
            sections=sections,
            metadata={"file_type": "html"}
        )

    def get_plain_text(self, doc: DocumentStructure) -> str:
        def _extract_text(sections: List[Section]) -> str:
            text = ""
            for section in sections:
                text += f"{'#' * section.level} {section.title}\n\n"
                text += section.content + "\n\n"
                text += _extract_text(section.subsections)
            return text

        return _extract_text(doc.sections)