
import json
from pathlib import Path
from typing import Any

from pptx import Presentation


def extract_pptx_tables(
    pptx_path: str | Path,
    output_json_path: str | Path,
) -> list[dict[str, Any]]:
    pptx_path = Path(pptx_path).resolve()
    output_json_path = Path(output_json_path).resolve()

    presentation = Presentation(str(pptx_path))
    extracted_tables = []

    for slide_number, slide in enumerate(presentation.slides, start=1):
        for shape_index, shape in enumerate(slide.shapes):
            if not shape.has_table:
                continue

            table = shape.table

            rows = [
                [cell.text.strip() for cell in row.cells]
                for row in table.rows
            ]

            extracted_tables.append(
                {
                    "table_id": f"slide_{slide_number:03d}_table_{shape_index:03d}",
                    "slide_number": slide_number,
                    "shape_index": shape_index,
                    "rows": rows,
                    "row_count": len(rows),
                    "column_count": len(table.columns),
                }
            )

    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_json_path.write_text(
        json.dumps(extracted_tables, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Extracted {len(extracted_tables)} tables")
    print(f"Saved tables: {output_json_path}")

    return extracted_tables
