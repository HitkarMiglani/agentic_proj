import json
import shutil
import tempfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, Protocol

import typst
from pypdf import PdfReader

TEMPLATE = Path(__file__).resolve().parents[2] / "templates" / "resume.typ"
FONT_DIRS = [Path("C:/Windows/Fonts"), Path("/usr/share/fonts")]


@dataclass(frozen=True)
class RenderOutput:
    pdf: bytes
    pages: int
    text: str
    bullet_lines: dict[int, int]  # fact id -> lines the bullet really occupies


class PdfRenderer(Protocol):
    def render(self, snapshot: dict[str, Any]) -> RenderOutput: ...


class TypstRenderer:
    """Compiles templates/resume.typ in a temp dir; the snapshot is read as JSON data only."""

    def render(self, snapshot: dict[str, Any]) -> RenderOutput:
        with tempfile.TemporaryDirectory() as workdir:
            root = Path(workdir)
            shutil.copy(TEMPLATE, root / "resume.typ")
            (root / "snapshot.json").write_text(json.dumps(snapshot), encoding="utf-8")
            source = str(root / "resume.typ")
            fonts = [str(p) for p in FONT_DIRS if p.exists()]
            pdf = typst.compile(source, root=str(root), font_paths=fonts)
            measured = json.loads(
                typst.query(
                    source, "<bullet-lines>", field="value", root=str(root), font_paths=fonts
                )
            )
        reader = PdfReader(BytesIO(pdf))
        text = "\n".join(page.extract_text() for page in reader.pages)
        return RenderOutput(
            pdf=pdf,
            pages=len(reader.pages),
            text=text,
            bullet_lines={int(m["id"]): int(m["lines"]) for m in measured},
        )
