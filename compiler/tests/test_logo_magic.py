"""RM764: the extension names the image, the header can contradict it, and the bytes still ship."""

import base64
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import (
    LOG_IMAGE_MAGIC,
    compile_module,
    reverse_module,
    validate_spec,
)
from just_dna_format import manifest
from just_dna_format.integrity import sha256_file
from just_dna_format.manifest import LOGO_EXTENSIONS

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_CODE = "logo_magic_mismatch"


def _image(ext: str) -> bytes:
    """Prefer a reference logo, accepting either JPEG spelling. The current corpus carries neither format."""
    for suffix in sorted(LOGO_EXTENSIONS):
        if LOG_IMAGE_MAGIC[suffix] == LOG_IMAGE_MAGIC[ext]:
            for path in sorted(_EXAMPLES.glob(f"*/logo.{suffix}")):
                return path.read_bytes()
    if ext == "png":
        # A complete one-pixel PNG, independent of the table being checked.
        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        )
    return LOG_IMAGE_MAGIC[ext]


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    return shutil.copytree(_EXAMPLES / "rs334_dosage", tmp_path / "spec")


def test_logo_and_log_images_share_the_format_table() -> None:
    assert manifest.IMAGE_MAGIC is LOG_IMAGE_MAGIC
    assert manifest.IMAGE_MAGIC.keys() == LOGO_EXTENSIONS


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("source", ["text", "empty", "jpeg", "short"])
def test_mislabeled_png_warns_once_and_round_trips(
    spec: Path, tmp_path: Path, strict: bool, source: str
) -> None:
    bare = compile_module(spec, tmp_path / "bare", strict=strict)
    assert bare.manifest is not None and _CODE not in bare.warnings_summary
    logo = spec / "logo.png"
    data = {
        "text": (spec / "README.md").read_bytes(),
        "empty": b"",
        "jpeg": _image("jpeg"),
        "short": _image("png")[: len(LOG_IMAGE_MAGIC["png"]) - 1],
    }[source]
    logo.write_bytes(data)
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and compiled.success and compiled.manifest is not None
    published = compiled.manifest
    assert published.logo is not None and published.logo.sha256 == sha256_file(logo)
    reverse_module(tmp_path / "out", tmp_path / "back")
    assert (tmp_path / "back" / logo.name).read_bytes() == data
    again = compile_module(tmp_path / "back", tmp_path / "again", strict=strict)
    assert again.manifest is not None and again.manifest.logo == published.logo
    for module in (published, again.manifest):
        assert module.artifact.digest == bare.manifest.artifact.digest
        assert module.content_signature == bare.manifest.content_signature
    for result in (checked, compiled, published.compilation, again):
        assert result.warnings_summary.get(_CODE) == 1
        assert [w for w in result.warnings if "logo.png" in w] == [
            "logo.png is not a PNG according to its leading bytes. Even matching leading bytes "
            "do not show that the rest of the file decodes. Replace the logo. Version 1.0 will refuse this mismatch."
        ]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("ext", sorted(LOGO_EXTENSIONS))
def test_matching_logo_ships_quietly(spec: Path, tmp_path: Path, strict: bool, ext: str) -> None:
    logo = spec / f"logo.{ext}"
    logo.write_bytes(_image(ext))
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and compiled.success and compiled.manifest is not None
    assert compiled.manifest.logo is not None and compiled.manifest.logo.sha256 == sha256_file(logo)
    for result in (checked, compiled, compiled.manifest.compilation):
        assert _CODE not in result.warnings_summary


@pytest.mark.parametrize(
    "ext", sorted(ext for ext in LOGO_EXTENSIONS if LOG_IMAGE_MAGIC[ext] == LOG_IMAGE_MAGIC["jpeg"])
)
def test_only_the_selected_logo_is_judged(spec: Path, tmp_path: Path, ext: str) -> None:
    (spec / "logo.png").write_bytes(_image("png"))
    explicit = tmp_path / f"portrait\ncopy.{ext.upper()}"
    explicit.write_bytes(_image("png"))
    compiled = compile_module(spec, tmp_path / "out", logo_file=explicit, strict=True)
    assert compiled.success
    assert compiled.warnings_summary.get(_CODE) == 1
    assert any(f"{explicit.name!r} is not a JPEG" in w for w in compiled.warnings)
    explicit.write_bytes(_image(ext))
    (spec / "logo.png").write_bytes(b"")
    clean = compile_module(spec, tmp_path / "clean", logo_file=explicit, strict=True)
    assert clean.success and _CODE not in clean.warnings_summary


@pytest.mark.parametrize("strict", [False, True])
def test_unreadable_logo_refuses_before_output(spec: Path, tmp_path: Path, strict: bool) -> None:
    logo = spec / "logo.png"
    logo.touch(mode=0)
    if logo.stat().st_mode & 0o777:
        pytest.skip("file permissions unavailable")
    try:
        logo.read_bytes()
    except PermissionError:
        pass
    else:
        pytest.skip("this user can read a mode-zero file")

    out = tmp_path / "out"
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, out, strict=strict)
    assert not checked.valid and not compiled.success
    assert checked.errors == compiled.errors
    assert checked.errors_summary == compiled.errors_summary == {"logo_unreadable": 1}
    assert "logo.png could not be read" in checked.errors[0]
    assert _CODE not in checked.warnings_summary and _CODE not in compiled.warnings_summary
    assert not out.exists()


def test_directory_named_logo_is_not_selected(spec: Path, tmp_path: Path) -> None:
    (spec / "logo.png").mkdir()
    assert validate_spec(spec, strict=True).valid
    compiled = compile_module(spec, tmp_path / "out", strict=True)
    assert compiled.success and compiled.manifest and compiled.manifest.logo is None


@pytest.mark.parametrize("strict", [False, True])
def test_rm793_unreadable_readme_refuses_before_output(spec: Path, tmp_path: Path, strict: bool) -> None:
    readme = spec / "README.md"
    readme.chmod(0)
    try:
        readme.read_bytes()
    except PermissionError:
        pass
    else:
        pytest.skip("this user can read a mode-zero file")
    out = tmp_path / "out"
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, out, strict=strict)
    assert not checked.valid and not compiled.success
    assert checked.errors == compiled.errors
    assert checked.errors_summary == compiled.errors_summary == {"readme_unreadable": 1}
    assert "README.md could not be read" in checked.errors[0]
    assert not out.exists()


def test_rm793_explicit_readme_takes_precedence(spec: Path, tmp_path: Path) -> None:
    chosen = tmp_path / "chosen.md"
    chosen.touch(mode=0)
    try:
        chosen.read_bytes()
    except PermissionError:
        pass
    else:
        pytest.skip("this user can read a mode-zero file")
    assert validate_spec(spec).valid
    out = tmp_path / "out"
    result = compile_module(spec, out, readme_file=chosen)
    assert result.errors_summary == {"readme_unreadable": 1}
    assert "chosen.md could not be read" in result.errors[0]
    assert not out.exists()


@pytest.mark.parametrize("name", ["verification.json", "derived/verification.json", "run.log"])
@pytest.mark.parametrize("strict", [False, True])
def test_remaining_ancillary_files_refuse_before_output(
    spec: Path, tmp_path: Path, name: str, strict: bool
) -> None:
    path = spec / name
    logs = None
    if name == "run.log":
        path.touch()
        logs = [path]
    elif path.parent != spec:
        path.parent.mkdir()
        (spec / path.name).rename(path)
    path.chmod(0)
    try:
        path.read_bytes()
    except PermissionError:
        pass
    else:
        pytest.skip("this user can read a mode-zero file")
    out = tmp_path / "out"
    pre = validate_spec(spec, strict=strict, log_files=logs)
    built = compile_module(spec, out, strict=strict, log_files=logs)
    assert not pre.valid and not built.success and not out.exists()
    assert pre.errors == built.errors
    assert pre.errors_summary == built.errors_summary == {"readme_unreadable": 1}
    assert f"{path.name} could not be read" in pre.errors[0]


def test_compile_refuses_explicit_unreadable_log_outside_spec(spec: Path, tmp_path: Path) -> None:
    log = tmp_path / "external.log"
    log.touch(mode=0)
    try:
        log.read_bytes()
    except PermissionError:
        pass
    else:
        pytest.skip("this user can read a mode-zero file")
    out = tmp_path / "out"
    built = compile_module(spec, out, log_files=[log])
    assert built.errors_summary == {"readme_unreadable": 1}
    assert log.name in built.errors[0] and not out.exists()
