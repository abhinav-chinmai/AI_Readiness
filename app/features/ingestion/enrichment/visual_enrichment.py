
import json
import random
import time
from pathlib import Path
from typing import Any, Iterable

from google import genai
from google.genai import errors, types


DEFAULT_MODEL = "gemini-3.5-flash"

MAX_DOCUMENT_CONTEXT_CHARS = 8_000
MAX_VISUAL_CONTEXT_CHARS = 8_000


VISUAL_PROMPT = """
Analyze the attached image as one visual element from a larger document.

Use the document context, nearby extracted text, and summaries of
previously analyzed visual elements from this same document.

Use previous visual summaries to understand terminology, abbreviations,
entities, and continuity. However, ground the current visual's description
primarily in the attached image.

Describe:
- The visual's purpose and main message.
- Important objects, components, systems, and actors.
- Labels, annotations, and visible values.
- Relationships, arrows, dependencies, and data flows.
- Logical groupings, layers, boundaries, and hierarchy.
- Connections to the surrounding document, where supported by evidence.

Do not invent unreadable labels or unstated relationships.
Distinguish visible facts from contextual inferences.
Explicitly mention ambiguity where necessary.

Return concise, retrieval-friendly natural-language prose.
Do not return JSON or Markdown tables.
"""


def build_visual_context(
    records: list[dict[str, Any]],
) -> tuple[str, list[str]]:
    """
    Build context from previous successful visual summaries.

    Recent summaries are prioritized when the context limit is reached.
    The selected summaries are returned in chronological order.
    """

    successful_records = [
        record
        for record in records
        if record.get("processing_status") == "success"
        and record.get("summary")
    ]

    selected = []
    total_chars = 0

    for record in reversed(successful_records):
        element_id = record["element_id"]
        summary = record["summary"].strip()

        section = f"{element_id}:\n{summary}\n\n"

        if total_chars + len(section) > MAX_VISUAL_CONTEXT_CHARS:
            break

        selected.append(record)
        total_chars += len(section)

    selected.reverse()

    context = "\n".join(
        f'{record["element_id"]}:\n{record["summary"]}'
        for record in selected
    )

    context_ids = [
        record["element_id"]
        for record in selected
    ]

    return context, context_ids


def save_summaries(
    records: list[dict[str, Any]],
    output_path: Path,
) -> None:
    """Persist results atomically after every visual element."""

    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = output_path.with_suffix(
        output_path.suffix + ".tmp"
    )

    temporary_path.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    temporary_path.replace(output_path)


def summarize_visual(
    image_path: Path,
    client: genai.Client,
    model: str,
    document_context: str,
    nearby_text: str,
    previous_visual_context: str,
    max_attempts: int = 4,
) -> str:

    prompt = f"""
DOCUMENT CONTEXT:
{document_context or "No document-level text context available."}

NEARBY TEXT:
{nearby_text or "No nearby text available."}

PREVIOUS VISUAL ELEMENTS FROM THIS DOCUMENT:
{previous_visual_context or "No previously analyzed visual elements."}

CURRENT VISUAL:
Analyze the attached image.

{VISUAL_PROMPT}
"""

    image_bytes = image_path.read_bytes()

    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model=model,
                contents=[
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type="image/png",
                    ),
                    prompt,
                ],
            )

            if not response.text:
                raise ValueError(
                    "Gemini returned an empty visual summary."
                )

            return response.text.strip()

        except errors.APIError as error:
            if (
                getattr(error, "code", None) != 503
                or attempt == max_attempts - 1
            ):
                raise

            delay = 5 * (2 ** attempt) + random.uniform(0, 2)

            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {delay:.1f}s"
            )

            time.sleep(delay)

    raise RuntimeError("Visual summarization failed.")


def process_visual_elements(
    elements: Iterable[dict[str, Any]],
    source_document: str | Path,
    client: genai.Client,
    output_json_path: str | Path,
    document_context: str = "",
    model: str = DEFAULT_MODEL,
) -> list[dict[str, Any]]:
    """
    Process visual elements sequentially.

    Each element requires:
        element_id
        element_type
        image_path
        location

    Optional:
        nearby_text
        image_reference
        extraction_error

    Context is isolated to this source document.
    """

    source_path = Path(source_document).resolve()
    output_path = Path(output_json_path).resolve()

    document_context = (
        document_context or ""
    )[:MAX_DOCUMENT_CONTEXT_CHARS]

    elements = list(elements)
    records: list[dict[str, Any]] = []

    for index, element in enumerate(elements, start=1):

        element_id = str(element["element_id"])

        previous_context, context_ids = build_visual_context(
            records
        )

        record = {
            "element_id": element_id,
            "element_type": element.get(
                "element_type", "image"
            ),
            "source_document": source_path.name,
            "location": element.get("location", {}),
            "image_reference": element.get(
                "image_reference",
                {
                    "document": str(source_path),
                    "element_id": element_id,
                },
            ),
            "context_visual_elements": context_ids,
            "processed_by": model,
        }

        print(
            f"Processing {element_id} "
            f"({index}/{len(elements)})"
        )

        extraction_error = element.get("extraction_error")
        image_path = element.get("image_path")

        if extraction_error:
            record["processing_status"] = "failed"
            record["error"] = str(extraction_error)

        elif not image_path:
            record["processing_status"] = "failed"
            record["error"] = "Image path was not provided."

        else:
            try:
                record["summary"] = summarize_visual(
                    image_path=Path(image_path),
                    client=client,
                    model=model,
                    document_context=document_context,
                    nearby_text=str(
                        element.get("nearby_text", "")
                    ),
                    previous_visual_context=previous_context,
                )

                record["processing_status"] = "success"

            except Exception as error:
                record["processing_status"] = "failed"
                record["error"] = (
                    f"{type(error).__name__}: {error}"
                )

                print(f"Failed {element_id}: {error}")

        records.append(record)

        # Save after each element so completed work isn't lost.
        save_summaries(records, output_path)

    print(f"Saved visual summaries: {output_path}")

    return records
