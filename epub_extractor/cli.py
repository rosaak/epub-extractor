import logging
import typer
from pathlib import Path
from epub_extractor.core import (
    get_sanitized_book_name,
    resolve_output_dir,
    extract_images,
    convert_chapters,
)

app = typer.Typer(help="EPUB to Markdown CLI")


def setup_logging(out_dir: Path) -> None:
    log_dir = out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_dir / "extract.log"),
            logging.StreamHandler(),
        ],
    )


@app.command()
def convert(
    epub_path: Path = typer.Argument(..., help="Path to .epub file"),
    output_base: Path = typer.Option(None, "--output", "-o", help="Output folder name (created in current directory)"),
) -> None:
    """Convert EPUB to markdown with images."""
    if not epub_path.exists():
        typer.echo(f"Error: {epub_path} not found.")
        raise typer.Exit(code=1)

    book_name = get_sanitized_book_name(epub_path)
    folder_name = output_base.name if output_base else book_name
    out_dir = resolve_output_dir(Path("."), folder_name)
    setup_logging(out_dir)
    logging.info(f"Processing book: {book_name} into {out_dir}")
    extract_images(epub_path, out_dir)
    convert_chapters(epub_path, out_dir, book_name)
    logging.info("Conversion complete.")
