import logging
import re
import zipfile
import tempfile
import shutil
from pathlib import Path
from ebooklib import epub
import ebooklib
from markitdown import MarkItDown

logging.getLogger(__name__).addHandler(logging.NullHandler())
logger = logging.getLogger(__name__)


def get_sanitized_book_name(epub_path: Path) -> str:
    """Extract and sanitize EPUB title for use as file/directory name.
    
    Args:
        epub_path: Path to the EPUB file.
        
    Returns:
        Sanitized title string (max 100 chars, alphanumeric/underscores only).
    """
    book = epub.read_epub(epub_path)
    title = book.get_metadata('DC', 'title')[0][0]
    clean = re.sub(r'[^a-zA-Z0-9_]', '_', title)
    return clean[:100].strip('_')


def resolve_output_dir(base: Path, book_name: str) -> Path:
    target = base / book_name
    counter = 1
    while target.exists():
        target = base / f"{book_name}_{counter}"
        counter += 1
    target.mkdir(parents=True)
    return target


def extract_images(epub_path: Path, output_dir: Path) -> None:
    img_dir = output_dir / "images"
    img_dir.mkdir(exist_ok=True)
    with zipfile.ZipFile(epub_path, 'r') as z:
        for info in z.infolist():
            if info.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.svg')):
                filename = Path(info.filename).name
                target_path = img_dir / filename
                with z.open(info) as source, open(target_path, "wb") as target:
                    shutil.copyfileobj(source, target)
                logger.info(f"Extracted image: {filename}")


def fix_markdown_links(content: str) -> str:
    return re.sub(
        r'!\[([^\]]*)\]\(([^)]+)\)',
        lambda m: f"![{m.group(1)}](images/{Path(m.group(2)).name})",
        content,
    )


def convert_chapters(epub_path: Path, output_dir: Path, book_name: str) -> None:
    md = MarkItDown()
    book = epub.read_epub(epub_path)
    chapters = [
        item for item in book.get_items()
        if item.get_type() == ebooklib.ITEM_DOCUMENT
    ]
    for i, chapter in enumerate(chapters, 1):
        content = chapter.get_content()
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)
        try:
            result = md.convert(str(tmp_path))
            fixed_content = fix_markdown_links(result.text_content)
            out_file = output_dir / f"{book_name}_chap_{i:03d}.md"
            out_file.write_text(fixed_content, encoding='utf-8')
            logger.info(f"Converted: {out_file.name}")
        finally:
            tmp_path.unlink()


def convert_epub(epub_path: Path | str, output_dir: Path | str | None = None) -> Path:
    epub_path = Path(epub_path)
    book_name = get_sanitized_book_name(epub_path)
    if output_dir is not None:
        output_dir = Path(output_dir)
        out_dir = resolve_output_dir(output_dir.parent, output_dir.name)
    else:
        out_dir = resolve_output_dir(Path("."), book_name)
    logger.info(f"Processing book: {book_name} into {out_dir}")
    extract_images(epub_path, out_dir)
    convert_chapters(epub_path, out_dir, book_name)
    logger.info("Conversion complete.")
    return out_dir
