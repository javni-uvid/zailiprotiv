"""Keep GHSA-rr9w-vmjp-9cg9 out of the application while waiting for a patched Pillow."""

import ast
import io
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from zailiprotiv import arhiva, card


def test_no_image_math_import_in_application():
    root = Path(__file__).resolve().parents[1]
    for folder in ("src", "live/uzivo", "tools"):
        for path in (root / folder).rglob("*.py"):
            code = path.read_text(encoding="utf-8-sig")
            if "ImageMath" not in code and "_imagingmath" not in code:
                continue
            for node in ast.walk(ast.parse(code)):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    prefix = (node.module or "") + "." if isinstance(node, ast.ImportFrom) else ""
                    for name in node.names:
                        assert prefix + name.name not in ("PIL.ImageMath", "PIL._imagingmath"), path


def test_archive_decodes_only_the_requested_png(monkeypatch):
    result = SimpleNamespace(returncode=0)
    monkeypatch.setattr(arhiva.subprocess, "run", lambda *args, **kwargs: result)
    for fmt in ("PNG", "TIFF"):
        buffer = io.BytesIO()
        Image.new("RGB", (8, 8)).save(buffer, format=fmt)
        result.stdout = buffer.getvalue()
        frame = arhiva.frame("unused", 0)
        if fmt == "PNG":
            assert frame.size == (8, 8) and frame.mode == "RGB"
        else:
            assert frame is None


def test_disguised_tiff_uses_initials_instead_of_a_portrait(tmp_path):
    photo = tmp_path / "portrait.jpg"

    def render(path):
        output = tmp_path / "card.png"
        card.dark(output, "Predlog", "Zakon", "", None, True, (("Vera Antić", path),))
        return output.read_bytes()

    initials = render(None)
    for fmt in ("TIFF", "JPEG", "PNG"):
        Image.new("RGB", (80, 80), "red").save(photo, format=fmt)
        assert (render(photo) == initials) == (fmt == "TIFF")
