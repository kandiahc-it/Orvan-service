import csv
import io
import json
import re
from typing import Any, Dict, List
from bs4 import BeautifulSoup
import docx
import pypdf


class DocumentChunker:
    """
    Parses, sanitizes, and chunks heterogeneous business documents:
    - PDFs, DOCX, CSV, Web URLs (including metadata + JSON-LD + semantic DOM), and Raw FAQs
    - Strips repetitive page footers, TOC dot-leaders, and boilerplate
    - Chunks text cleanly into 250-450 token segments with ~40-token overlap
    - Preserves concise, bounded section hierarchy breadcrumbs
    """

    TARGET_CHUNK_TOKENS = 380
    OVERLAP_TOKENS = 45
    CHARS_PER_TOKEN = 4

    BOILERPLATE_PATTERNS = [
        r"(?i)cookie policy.*?(accept|decline)",
        r"(?i)all rights reserved\b.*?(copyright|\d{4})?",
        r"(?i)terms of service\s*\|\s*privacy policy",
        r"(?i)subscribe to our newsletter",
        r"(?i)follow us on (twitter|facebook|instagram|linkedin)",
        r"(?i)powered by (shopify|woocommerce|wordpress|zendesk)",
        r"(?i)copyright\s*©?\s*\d{4}[^.\n]{0,80}\.\s*proprietary\s*(and|&)\s*confidential\.?",
        r"(?i)proprietary\s*(and|&)\s*confidential\.?",
        r"\.{6,}\s*\d*",  # Table of contents dot-leaders
    ]

    @classmethod
    def sanitize_text(cls, text: str) -> str:
        """Removes boilerplate patterns, normalizes whitespace, and strips control chars."""
        cleaned = text
        for pat in cls.BOILERPLATE_PATTERNS:
            cleaned = re.sub(pat, " ", cleaned)
        # Normalize horizontal whitespace while preserving line breaks for section parsing
        cleaned = re.sub(r"[ \t]+", " ", cleaned)
        cleaned = re.sub(r"\n[ \t]+", "\n", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    @classmethod
    def parse_pdf(cls, file_bytes: bytes) -> str:
        """Extracts text from PDF bytes."""
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        pages_text = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                pages_text.append(f"## Page {i + 1}\n{text.strip()}")
        return "\n\n".join(pages_text)

    @classmethod
    def parse_docx(cls, file_bytes: bytes) -> str:
        """Extracts text, headers, and tables from DOCX bytes."""
        doc = docx.Document(io.BytesIO(file_bytes))
        paragraphs = []
        for p in doc.paragraphs:
            txt = p.text.strip()
            if txt:
                if p.style.name.startswith("Heading"):
                    paragraphs.append(f"## {txt}")
                else:
                    paragraphs.append(txt)

        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))

        return "\n\n".join(paragraphs)

    @classmethod
    def parse_csv(cls, file_bytes: bytes) -> str:
        """Parses CSV tabular data into semantic natural language statements."""
        decoded = file_bytes.decode("utf-8", errors="replace")
        reader = csv.reader(io.StringIO(decoded))
        rows = list(reader)
        if not rows:
            return ""

        headers = [h.strip() for h in rows[0]]
        statements = []

        for row in rows[1:]:
            if not any(row):
                continue
            row_items = []
            for h, val in zip(headers, row):
                val_clean = val.strip()
                if val_clean:
                    row_items.append(f"{h}: {val_clean}")
            if row_items:
                statements.append(" • " + ", ".join(row_items))

        return "\n".join(statements)

    @classmethod
    def _extract_json_ld_lines(cls, soup: BeautifulSoup) -> List[str]:
        """Extracts readable entities from schema.org JSON-LD blocks before script stripping."""
        lines: List[str] = []
        skip_keys = {"@context", "@type", "url", "image", "logo"}
        for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
            raw_json = (tag.string or tag.get_text() or "").strip()
            if not raw_json:
                continue
            try:
                data = json.loads(raw_json)
            except Exception:
                continue

            items = data if isinstance(data, list) else [data]
            for item in items:
                if not isinstance(item, dict):
                    continue
                schema_type = item.get("@type", "Info")
                parts = []
                for k, v in item.items():
                    if k in skip_keys or not v:
                        continue
                    if isinstance(v, list):
                        v_str = ", ".join(str(x) for x in v if x)
                    elif isinstance(v, dict):
                        v_str = ", ".join(f"{sub_k}: {sub_v}" for sub_k, sub_v in v.items() if sub_k not in skip_keys and sub_v)
                    else:
                        v_str = str(v).strip()
                    if v_str:
                        parts.append(f"{k}: {v_str}")
                if parts:
                    lines.append(f"{schema_type} — " + "; ".join(parts))
        return lines

    @classmethod
    def parse_html(cls, html_content: str) -> str:
        """
        Extracts rich semantic content from HTML:
        - Preserves <title>, meta descriptions, and JSON-LD structured data
        - Walks headings (h1-h6), paragraphs, lists, tables, and leaf blocks
        - Deduplicates boilerplate without wiping <header> hero sections
        """
        soup = BeautifulSoup(html_content, "html.parser")
        lines: List[str] = []
        seen_lines = set()

        def add_line(text: str, prefix: str = "") -> None:
            clean = re.sub(r"\s+", " ", text).strip()
            if not clean:
                return
            normalized_key = clean.lower()
            if normalized_key in seen_lines:
                return
            seen_lines.add(normalized_key)
            lines.append(f"{prefix}{clean}" if prefix else clean)

        # 1. Extract metadata & JSON-LD structured facts from <head>
        title = soup.title.get_text(strip=True) if soup.title else ""
        if title:
            add_line(title, prefix="# ")

        for meta_attr in (
            {"name": "description"},
            {"property": "og:description"},
            {"name": "twitter:description"},
            {"name": "keywords"},
            {"name": "author"},
        ):
            meta_tag = soup.find("meta", attrs=meta_attr)
            if meta_tag and meta_tag.get("content"):
                label = meta_attr.get("name") or meta_attr.get("property") or "summary"
                if label in ("keywords", "author"):
                    add_line(f"{label.capitalize()}: {meta_tag['content']}")
                else:
                    add_line(meta_tag["content"])

        for ld_line in cls._extract_json_ld_lines(soup):
            add_line(ld_line)

        # 2. Remove non-visible/technical tags (keep <header> since hero copy often lives inside it!)
        for elem in soup(["script", "style", "noscript", "svg", "iframe", "template"]):
            elem.decompose()

        body = soup.body or soup

        # Strip <nav> only if body has rich substantive content outside nav
        nav_tags = body.find_all("nav")
        if nav_tags:
            non_nav_len = len(body.get_text(" ", strip=True)) - sum(len(n.get_text(" ", strip=True)) for n in nav_tags)
            if non_nav_len > 200:
                for nav in nav_tags:
                    nav.decompose()

        # 3. Walk meaningful semantic tags in DOM order
        block_tags = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "dt", "dd", "blockquote", "tr"}
        container_leaf_tags = {"div", "span", "section", "article", "header", "footer", "td", "th", "a"}
        cta_labels = {"explore", "view", "demo", "link", "visit", "github", "more", "learn more", "website"}

        for elem in body.find_all(list(block_tags | container_leaf_tags)):
            tag_name = elem.name.lower()

            if tag_name in ("h1", "h2"):
                add_line(elem.get_text(" ", strip=True), prefix="## ")
            elif tag_name in ("h3", "h4", "h5", "h6"):
                add_line(elem.get_text(" ", strip=True), prefix="### ")
            elif tag_name == "tr":
                cells = [c.get_text(" ", strip=True) for c in elem.find_all(["th", "td"]) if c.get_text(strip=True)]
                if cells:
                    add_line(" | ".join(cells))
            elif tag_name == "a":
                href = (elem.get("href") or "").strip()
                txt = elem.get_text(" ", strip=True)
                if href.startswith(("http://", "https://", "mailto:")):
                    clean_href = href.split("?")[0] if "utm_" in href else href
                    if txt.lower() in cta_labels or not txt:
                        add_line(f"Link ({txt or 'URL'}): {clean_href}")
                    elif not elem.find_parent(list(block_tags)) and len(txt) >= 3:
                        add_line(f"{txt}: {clean_href}")
            elif tag_name in ("p", "li", "dt", "dd", "blockquote"):
                txt = elem.get_text(" ", strip=True)
                if len(txt) >= 3:
                    add_line(txt)
            elif tag_name == "span":
                # Only skip span when an enclosing block tag or leaf container captures it
                if elem.find_parent(list(block_tags)):
                    continue
                parent_box = elem.find_parent(["div", "section", "article", "header", "footer", "a"])
                if parent_box and not parent_box.find(list(block_tags | {"div", "section", "article"})):
                    continue
                txt = elem.get_text(" ", strip=True)
                if len(txt) >= 3:
                    add_line(txt)
            elif tag_name in ("div", "section", "article", "header", "footer"):
                if not elem.find(list(block_tags | {"div", "section", "article"})):
                    txt = elem.get_text(" ", strip=True)
                    if len(txt) >= 3:
                        add_line(txt)

        # Fallback: if structured traversal captured almost nothing, extract all body text lines
        body_text_only = body.get_text("\n", strip=True)
        if len("\n".join(lines)) < 150 and body_text_only:
            for raw_line in body_text_only.splitlines():
                if len(raw_line.strip()) >= 3:
                    add_line(raw_line)

        raw_text = "\n\n".join(lines)
        return cls.sanitize_text(raw_text)

    @classmethod
    def parse_document(cls, file_bytes: bytes, filename: str) -> str:
        """Auto-detects document format from extension and extracts raw sanitized text."""
        ext = filename.lower().split(".")[-1]
        if ext == "pdf":
            raw = cls.parse_pdf(file_bytes)
        elif ext in ("docx", "doc"):
            raw = cls.parse_docx(file_bytes)
        elif ext == "csv":
            raw = cls.parse_csv(file_bytes)
        elif ext in ("html", "htm"):
            raw = cls.parse_html(file_bytes.decode("utf-8", errors="replace"))
        else:
            raw = file_bytes.decode("utf-8", errors="replace")

        return cls.sanitize_text(raw)

    @classmethod
    def chunk_text(cls, text: str, document_title: str = "") -> List[Dict[str, Any]]:
        """
        Partitions sanitized text into bounded overlapping semantic chunks (~250-450 tokens)
        with clean, bounded section breadcrumb headers.
        """
        clean_text = text.strip()
        if not clean_text:
            return []

        target_words = int(cls.TARGET_CHUNK_TOKENS * 0.75)  # ~285 words
        overlap_words = int(cls.OVERLAP_TOKENS * 0.75)      # ~34 words
        max_body_chars = cls.TARGET_CHUNK_TOKENS * cls.CHARS_PER_TOKEN  # ~1520 chars

        # Split into lines first so markdown headings (# / ## / ###) never swallow body text
        lines = [ln.strip() for ln in clean_text.splitlines() if ln.strip()]

        # Build (header_context, word_tokens) units preserving top-section + subsection breadcrumbs
        units: List[tuple[str, List[str]]] = []
        top_section = (document_title or "General Policy")[:45]
        active_header = (document_title or "General Policy")[:80]

        for line in lines:
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                heading_text = line.lstrip("#").strip()
                if level == 1 and heading_text:
                    top_section = heading_text[:45]
                    active_header = heading_text[:85]
                elif heading_text:
                    sub_clean = heading_text[:42]
                    if top_section and top_section.lower() not in sub_clean.lower():
                        active_header = f"{top_section} | {sub_clean}"[:85]
                    else:
                        active_header = heading_text[:85]
                units.append((active_header, line.split()))
            else:
                line_words = line.split()
                # Split oversized lines cleanly by BOTH word and character budget
                if len(line_words) > target_words or len(line) > max_body_chars:
                    sub_buf: List[str] = []
                    sub_chars = 0
                    for w in line_words:
                        if sub_buf and (len(sub_buf) >= target_words or sub_chars + len(w) + 1 > max_body_chars):
                            units.append((active_header, sub_buf))
                            sub_buf = []
                            sub_chars = 0
                        sub_buf.append(w)
                        sub_chars += len(w) + 1
                    if sub_buf:
                        units.append((active_header, sub_buf))
                else:
                    units.append((active_header, line_words))

        if not units:
            return []

        chunks: List[Dict[str, Any]] = []
        current_words: List[str] = []
        current_chars = 0
        chunk_header = units[0][0]
        chunk_index = 0

        def flush_chunk(words_buf: List[str], header_label: str) -> None:
            nonlocal chunk_index
            if not words_buf:
                return
            body = " ".join(words_buf).strip()
            prefix_label = f"{document_title} | {header_label}" if document_title and document_title != header_label and len(document_title) <= 50 else header_label
            prefix_label = prefix_label[:90]
            if not body.startswith(f"[{prefix_label}]"):
                formatted_chunk = f"[{prefix_label}]\n{body}"
            else:
                formatted_chunk = body

            token_count = max(1, len(formatted_chunk) // cls.CHARS_PER_TOKEN)
            chunks.append({
                "chunk_index": chunk_index,
                "text_content": formatted_chunk,
                "token_count": token_count,
                "header_context": header_label
            })
            chunk_index += 1

        for unit_header, unit_words in units:
            unit_chars = sum(len(w) + 1 for w in unit_words)
            if current_words and (len(current_words) + len(unit_words) > target_words or current_chars + unit_chars > max_body_chars):
                flush_chunk(current_words, chunk_header)
                # Keep bounded word overlap for cross-chunk continuity
                overlap_slice = current_words[-overlap_words:] if overlap_words > 0 else []
                # Cap overlap characters too
                while overlap_slice and sum(len(w) + 1 for w in overlap_slice) > max_body_chars // 4:
                    overlap_slice = overlap_slice[1:]
                current_words = overlap_slice
                current_chars = sum(len(w) + 1 for w in current_words)
                chunk_header = unit_header

            if not current_words:
                chunk_header = unit_header

            # If a single unit still exceeds max_body_chars, emit it in bounded slices
            if unit_chars > max_body_chars and not current_words:
                sub_buf: List[str] = []
                sub_chars = 0
                for w in unit_words:
                    if sub_buf and sub_chars + len(w) + 1 > max_body_chars:
                        flush_chunk(sub_buf, unit_header)
                        sub_buf = []
                        sub_chars = 0
                    sub_buf.append(w)
                    sub_chars += len(w) + 1
                current_words = sub_buf
                current_chars = sub_chars
            else:
                current_words.extend(unit_words)
                current_chars += unit_chars

        if current_words:
            flush_chunk(current_words, chunk_header)

        return chunks


chunker = DocumentChunker()
