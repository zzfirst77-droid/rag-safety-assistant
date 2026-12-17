"""支持 TXT、Markdown、PDF、DOCX；每个 PDF 页单独保留页码。"""
from pathlib import Path
import re

def parse_file(path: str):
    """抽取支持格式的文本，并尽量保留 PDF 页或 Word 段落位置。"""
    suffix = Path(path).suffix.lower()
    if suffix in (".txt", ".md"):
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        if suffix == ".md" and re.search(r"(?m)^###\s+\d{3}\s+\|", text):
            # 演示语料用“### 001 | ...”标记单条规则；分开解析能保留可引用的条目序号。
            entries = re.split(r"(?m)(?=^###\s+\d{3}\s+\|)", text)
            entries = [entry.strip() for entry in entries if re.match(r"###\s+\d{3}\s+\|", entry.strip())]
            return [(number, entry) for number, entry in enumerate(entries, start=1)]
        return [(page, text) for page, text in enumerate(text.split("\f"), start=1) if text.strip()]
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        return [(number, page.extract_text() or "") for number, page in enumerate(reader.pages, start=1)]
    if suffix == ".docx":
        from docx import Document as DocxDocument
        document = DocxDocument(path)
        # DOCX 没有统一可靠的页码元数据，因此用“段落”作为来源定位。
        return [(number, paragraph.text) for number, paragraph in enumerate(document.paragraphs, start=1) if paragraph.text.strip()]
    raise ValueError("文件格式不支持，请上传 TXT、Markdown、PDF 或 DOCX。")

def split_text(text: str, chunk_size=500, overlap=80):
    """按字符数切分，保留重叠上下文；优先在句号/换行处分割。"""
    # 归一化空白，再优先在句界切分；重叠区让相邻块保留必要上下文。
    text = " ".join(text.replace("\u3000", " ").split())
    chunks, start = [], 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = max(text.rfind(mark, start + chunk_size // 2, end) for mark in "。；.!? ")
            if boundary > start:
                end = boundary + 1
        part = text[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks
