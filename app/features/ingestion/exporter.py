import json
from pathlib import Path

from docling_core.types.doc.document import DoclingDocument


def export_document(
    document: DoclingDocument,
    output_dir: Path,
    stem: str,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export structured JSON
    json_path = output_dir / f"{stem}.json"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(
            document.export_to_dict(),
            file,
            indent=2,
            ensure_ascii=False,
        )
    print(f"Exported structured JSON to: {json_path}")
    # Export Markdown
    markdown_path = output_dir / f"{stem}.md"

    markdown_path.write_text(
        document.export_to_markdown(),
        encoding="utf-8",
    )
    print(f"Exported Markdown to: {markdown_path}")
    return {
        "json": json_path,
        "markdown": markdown_path,
    }
