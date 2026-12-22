
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pymupdf
from google import genai

from .visual_enrichment import (
    DEFAULT_MODEL,
    process_visual_elements,
)
from app.core.constants import env

DEFAULT_DPI = 160


def find_soffice() -> str:

    configured = os.getenv("SOFFICE_PATH")

    if configured:
        return configured

    executable = shutil.which("soffice")

    if executable:
        return executable

    candidates = [
        Path(
            r"C:/Program Files/LibreOffice/program/soffice.exe"
        ),
        Path(
            r"C:/Program Files (x86)/LibreOffice/program/soffice.exe"
        ),
    ]

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    raise FileNotFoundError(
        "LibreOffice not found. Add soffice to PATH "
        "or set SOFFICE_PATH."
    )


def convert_to_pdf(
    pptx_path: Path,
    output_dir: Path,
) -> Path:

    output_dir.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        [
            find_soffice(),
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(output_dir),
            str(pptx_path),
        ],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )

    pdf_path = output_dir / f"{pptx_path.stem}.pdf"

    if result.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(
            "LibreOffice conversion failed.\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )

    return pdf_path


def process_pptx_slides(
    pptx_path: str | Path,
    client: genai.Client,
    output_json_path: str | Path,
    model: str = DEFAULT_MODEL,
    dpi: int = DEFAULT_DPI,
    document_context: str = "",
) -> list[dict[str, Any]]:
    """
    Render complete PPTX slides and process them sequentially.

    The shared engine supplies document context and previous successful
    slide summaries to each subsequent slide.
    """

    pptx_path = Path(pptx_path).resolve()
    output_json_path = Path(output_json_path).resolve()

    if not pptx_path.is_file():
        raise FileNotFoundError(pptx_path)

    with tempfile.TemporaryDirectory(
        dir=env.TEMP_DIR
    ) as temporary_directory:

        temp_dir = Path(temporary_directory)

        pdf_path = convert_to_pdf(
            pptx_path,
            temp_dir / "pdf",
        )

        image_dir = temp_dir / "slides"
        image_dir.mkdir(parents=True)

        elements = []

        with pymupdf.open(pdf_path) as pdf:

            total_slides = len(pdf)

            print(
                f"Rendering {total_slides} complete slides "
                f"from {pptx_path.name}"
            )

            for number, page in enumerate(pdf, start=1):

                element_id = f"slide_{number:03d}"
                image_path = image_dir / f"{element_id}.png"

                # Render the entire slide, not individual shapes.
                page.get_pixmap(
                    dpi=dpi,
                    colorspace=pymupdf.csRGB,
                    alpha=False,
                ).save(image_path)

                elements.append({
                    "element_id": element_id,
                    "element_type": "slide",
                    "image_path": image_path,
                    "location": {
                        "slide_number": number
                    },
                    "image_reference": {
                        "document": str(pptx_path),
                        "slide_number": number,
                    },
                })

        return process_visual_elements(
            elements=elements,
            source_document=pptx_path,
            client=client,
            output_json_path=output_json_path,
            document_context=document_context,
            model=model,
        )
