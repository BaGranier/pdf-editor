"""Isolate render work from the API loop. Only the verified output crosses back."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from typing import IO

from fastapi import HTTPException, Request

MAX_PIPE_BYTES = 160 * 1024 * 1024
RENDER_TIMEOUT = 600


def _read_segments(stream: IO[bytes], table: dict[str, int]) -> dict[str, bytes]:
    result = {}
    for key, size in table.items():
        data = stream.read(size)
        if len(data) != size:
            raise ValueError("Incomplete export request")
        result[key] = data
    return result


def main() -> int:
    import fitz

    from app.main import export_organized_pdf, parse_organize_plan

    fitz.TOOLS.mupdf_display_errors(False)
    fitz.TOOLS.mupdf_display_warnings(False)
    try:
        stream = sys.stdin.buffer
        header = json.loads(stream.readline())
        sources = _read_segments(stream, header["sources"])
        images = _read_segments(stream, header["images"])
        warnings = []
        output = export_organized_pdf(
            sources, parse_organize_plan(header["plan"]), warnings, images
        )
        receipt = {
            "warnings": [warning.model_dump(by_alias=True) for warning in warnings]
        }
    except HTTPException as error:
        receipt = {"status": error.status_code, "message": error.detail}
        output = b""
    except Exception:
        receipt = {
            "status": 422,
            "message": "Le rendu du PDF sécurisé aplati a échoué.",
        }
        output = b""
    sys.stdout.buffer.write(json.dumps(receipt).encode("utf-8") + b"\n")
    sys.stdout.buffer.write(output)
    return 0


async def run_secure_export(
    request: Request,
    plan: str,
    sources: dict[str, bytes],
    images: dict[str, bytes],
) -> tuple[bytes, list[dict]]:
    size = sum(map(len, sources.values())) + sum(map(len, images.values()))
    if size > MAX_PIPE_BYTES:
        raise HTTPException(
            413, "Les sources du PDF sécurisé aplati dépassent 160 Mio."
        )
    launcher = (
        [sys.executable, "--secure-export-worker"]
        if getattr(sys, "frozen", False)
        else [sys.executable, "-m", "app.secure_export_worker"]
    )
    header = json.dumps(
        {
            "plan": plan,
            "sources": {key: len(value) for key, value in sources.items()},
            "images": {key: len(value) for key, value in images.items()},
        }
    ).encode("utf-8")
    try:
        process = subprocess.Popen(
            launcher,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
    except OSError as error:
        raise HTTPException(
            503, "Le moteur d’export sécurisé est indisponible."
        ) from error
    payload = b"".join((header, b"\n", *sources.values(), *images.values()))
    io_task = asyncio.create_task(asyncio.to_thread(process.communicate, payload))
    deadline = asyncio.get_running_loop().time() + RENDER_TIMEOUT
    try:
        while not io_task.done():
            if await request.is_disconnected():
                raise HTTPException(499, "Export annulé.")
            if asyncio.get_running_loop().time() >= deadline:
                raise HTTPException(
                    504, "Le rendu du PDF sécurisé a dépassé le délai autorisé."
                )
            await asyncio.wait({io_task}, timeout=0.1)
        raw, _ = await io_task
    finally:
        if process.poll() is None:
            process.kill()
        if not io_task.done():
            await asyncio.shield(io_task)
    if await request.is_disconnected():
        raise HTTPException(499, "Export annulé.")
    metadata, separator, output = raw.partition(b"\n")
    if process.returncode != 0 or not separator:
        raise HTTPException(
            422, "Le moteur n’a pas produit de PDF sécurisé vérifiable."
        )
    try:
        receipt = json.loads(metadata)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise HTTPException(
            422, "Le moteur n’a pas produit de PDF sécurisé vérifiable."
        ) from error
    if "status" in receipt:
        raise HTTPException(receipt["status"], receipt["message"])
    if not output.startswith(b"%PDF-"):
        raise HTTPException(
            422, "Le moteur n’a pas produit de PDF sécurisé vérifiable."
        )
    return output, receipt["warnings"]


if __name__ == "__main__":
    raise SystemExit(main())
