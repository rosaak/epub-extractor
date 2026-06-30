import pytest
import shutil
import zipfile
import tempfile
import logging
from pathlib import Path
from typer.testing import CliRunner
from unittest.mock import patch, MagicMock

from epub_extractor.cli import app, setup_logging
from epub_extractor.core import fix_markdown_links, get_sanitized_book_name, extract_images, convert_chapters, resolve_output_dir

runner = CliRunner()

@pytest.fixture
def dummy_epub(tmp_path):
    epub_path = tmp_path / "dummy.epub"
    with zipfile.ZipFile(epub_path, 'w') as zf:
        zf.writestr('OEBPS/images/test.jpg', b'fake image data')
        zf.writestr('OEBPS/images/other.png', b'fake image data')
    return epub_path

def test_convert_missing_file():
    result = runner.invoke(app, ["nonexistent.epub"])
    assert result.exit_code == 1
    assert "not found" in result.stdout

def test_resolve_output_dir_increment(tmp_path):
    base = tmp_path / "out"
    base.mkdir()
    (base / "book").mkdir()
    
    out = resolve_output_dir(base, "book")
    assert out.name == "book_1"

def test_resolve_output_dir_explicit(tmp_path):
    base = tmp_path
    out = resolve_output_dir(base, "explicit_dir")
    assert out.name == "explicit_dir"

def test_setup_logging(tmp_path):
    setup_logging(tmp_path)
    assert (tmp_path / "logs").exists()
    assert (tmp_path / "logs" / "extract.log").exists()

@patch('epub_extractor.core.epub.read_epub')
def test_get_sanitized_book_name(mock_read):
    mock_book = MagicMock()
    mock_book.get_metadata.return_value = [['Mock Book: @!# Title (2024)']]
    mock_read.return_value = mock_book
    
    name = get_sanitized_book_name(Path('fake.epub'))
    assert name == "Mock_Book______Title__2024"

def test_extract_images(dummy_epub, tmp_path):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    extract_images(dummy_epub, out_dir)
    
    assert (out_dir / "images").exists()
    assert (out_dir / "images" / "test.jpg").exists()
    assert (out_dir / "images" / "other.png").exists()

def test_fix_markdown_links():
    content = "Hello ![Alt Text](OEBPS/images/my_image.jpg) World"
    fixed = fix_markdown_links(content)
    assert fixed == "Hello ![Alt Text](images/my_image.jpg) World"
    
    content2 = "![img1](img1.png) ![img2](nested/path/img2.png)"
    assert fix_markdown_links(content2) == "![img1](images/img1.png) ![img2](images/img2.png)"

@patch('epub_extractor.core.epub.read_epub')
@patch('epub_extractor.core.MarkItDown')
def test_convert_chapters(mock_mid_class, mock_read, tmp_path):
    mock_item = MagicMock()
    mock_item.get_type.return_value = 9 # ebooklib.ITEM_DOCUMENT
    mock_item.get_content.return_value = b'<html><body><p>Chap 1</p></body></html>'
    
    mock_book = MagicMock()
    mock_book.get_items.return_value = [mock_item, mock_item]
    mock_read.return_value = mock_book
    
    mock_mid = MagicMock()
    mock_mid_result = MagicMock()
    mock_mid_result.text_content = "# Chapter\n![alt](test.png)"
    mock_mid.convert.return_value = mock_mid_result
    mock_mid_class.return_value = mock_mid
    
    convert_chapters(Path('fake.epub'), tmp_path, "TestBook")
    
    assert (tmp_path / "TestBook_chap_001.md").exists()
    assert (tmp_path / "TestBook_chap_002.md").exists()
    
    content = (tmp_path / "TestBook_chap_001.md").read_text()
    assert content == "# Chapter\n![alt](images/test.png)"

@patch('epub_extractor.core.epub.read_epub')
@patch('epub_extractor.core.MarkItDown')
def test_convert_cli_success(mock_mid_class, mock_read, dummy_epub, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    
    mock_book = MagicMock()
    mock_book.get_metadata.return_value = [['DummyTitle']]
    mock_item = MagicMock()
    mock_item.get_type.return_value = 9
    mock_item.get_content.return_value = b'<p>hi</p>'
    mock_book.get_items.return_value = [mock_item]
    mock_read.return_value = mock_book
    
    mock_mid = MagicMock()
    mock_mid_result = MagicMock()
    mock_mid_result.text_content = "hi"
    mock_mid.convert.return_value = mock_mid_result
    mock_mid_class.return_value = mock_mid
    
    result = runner.invoke(app, [str(dummy_epub)])
    
    assert result.exit_code == 0
    assert (tmp_path / "DummyTitle").exists()
    assert (tmp_path / "DummyTitle" / "logs" / "extract.log").exists()
    assert (tmp_path / "DummyTitle" / "DummyTitle_chap_001.md").exists()
    
    result2 = runner.invoke(app, [str(dummy_epub), "-o", "custom_dir"])
    assert result2.exit_code == 0
    assert (tmp_path / "custom_dir").exists()
