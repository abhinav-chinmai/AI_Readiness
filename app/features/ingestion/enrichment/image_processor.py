
import tempfile
from pathlib import Path
from typing import Any

from docling_core.types.doc.document import DoclingDocument
from google import genai
from app.core.constants import env
from .visual_enrichment import (
    DEFAULT_MODEL,
    process_visual_elements,
)


def get_picture_location(picture: Any) -> dict[str, Any]:
    """Extract page and bounding-box information from Docling."""

    location = {}
    provenance = getattr(picture, "prov", None) or []

    if provenance:
        first = provenance[0]

        page_number = getattr(first, "page_no", None)

        if page_number is not None:
            location["page_number"] = page_number

        bbox = getattr(first, "bbox", None)

        if bbox is not None:
            try:
                location["bbox"] = bbox.model_dump()
            except AttributeError:
                try:
                    location["bbox"] = bbox.dict()
                except AttributeError:
                    location["bbox"] = str(bbox)

    return location


def process_document_images(
    document: DoclingDocument,
    source_document: str | Path,
    client: genai.Client,
    model: str = DEFAULT_MODEL,
    output_json_path: str | Path | None = None,
    document_context: str | None = None,
) -> list[dict[str, Any]]:
    """
    Extract and analyze Docling pictures sequentially.

    Each image receives:
    - Document-level extracted text.
    - Its page/location metadata.
    - Summaries of earlier successful images in the same document.
    """

    source_path = Path(source_document).resolve()

    if output_json_path is None:
        raise ValueError(
            "output_json_path is required"
        )

    output_json_path = Path(output_json_path)

    output_json_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if document_context is None:
        try:
            document_context = document.export_to_markdown()
        except Exception:
            document_context = ""

    pictures = list(getattr(document, "pictures", []) or [])

    if not pictures:
        print(f"No pictures found in {source_path.name}")
        return []

    elements = []

    with tempfile.TemporaryDirectory(
        dir = env.TEMP_DIR
    ) as temporary_directory:

        temp_dir = Path(temporary_directory)

        for index, picture in enumerate(pictures, start=1):

            element_id = f"image_{index:03d}"
            image_path = temp_dir / f"{element_id}.png"

            location = get_picture_location(picture)

            element = {
                "element_id": element_id,
                "element_type": "image",
                "image_path": None,
                "location": location,
                "image_reference": {
                    "document": str(source_path),
                    "element_id": element_id,
                    **location,
                },
            }

            try:
                image = picture.get_image(document)

                if image is None:
                    raise ValueError(
                        "Docling returned no image for this picture."
                    )

                image.save(image_path, format="PNG")
                element["image_path"] = image_path

            except Exception as error:
                element["extraction_error"] = (
                    f"{type(error).__name__}: {error}"
                )

            elements.append(element)

        return process_visual_elements(
            elements=elements,
            source_document=source_path,
            client=client,
            output_json_path=output_json_path,
            document_context=document_context,
            model=model,
        )
