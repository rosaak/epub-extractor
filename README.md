# epub-extractor

Convert EPUB files to Markdown chapters with extracted images.

## Install

```bash
pip install git+https://github.com/rosaak/epub-extractor
```


## CLI usage

```bash
epub-extract mybook.epub
epub-extract mybook.epub --output custom_dir
```

The `--output` flag specifies a folder name created in the current directory.

Output structure:
```
BookTitle/
  images/          # extracted images
  logs/
    extract.log
  BookTitle_chap_001.md
  BookTitle_chap_002.md
  ...
```

## Library usage

```python
from epub_extractor import convert_epub, extract_images, fix_markdown_links

# Convert full book — returns Path to output directory
out = convert_epub("mybook.epub")
print(out)  # e.g. PosixPath('BookTitle')
out = convert_epub("mybook.epub", output_dir="custom_dir")

# Extract images only
from pathlib import Path
extract_images(Path("mybook.epub"), output_dir=Path("out/"))

# Fix markdown image links
fixed = fix_markdown_links("![alt](OEBPS/images/cover.jpg)")
# → "![alt](images/cover.jpg)"
```

## Dev

```bash
uv run pytest
```
