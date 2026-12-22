import json
from pathlib import Path

from docling_core.types.doc.document import DoclingDocument


def export_document(
    document: DoclingDocument,
    output_dir: Path,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export structured JSON
    json_path = output_dir / f"{document.name}.json"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(
            document.export_to_dict(),
            file,
            indent=2,
            ensure_ascii=False,
        )
    print(f"Exported structured JSON to: {output_dir / f'{document.name}.json'}")
    # Export Markdown
    markdown_path = output_dir / f"{document.name}.md"

    markdown_path.write_text(
        document.export_to_markdown(),
        encoding="utf-8",
    )
    print(f"Exported Markdown to: {output_dir / f'{document.name}.md'}")
    return {
        "json": json_path,
        "markdown": markdown_path,
    }
