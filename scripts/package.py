"""Build a manual installation ZIP from the integration's runtime files."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
component = root / "custom_components/regtel"
manifest = json.loads((component / "manifest.json").read_text())
assert manifest["domain"] == component.name
files = [component / "manifest.json", *component.glob("*.py"),
         *component.glob("translations/*.json"), *component.glob("brand/*.png")]
for lang in ("ru", "en"):
    json.loads((component / f"translations/{lang}.json").read_text())
target = root / "dist/regtel.zip"
target.parent.mkdir(exist_ok=True)
with ZipFile(target, "w", ZIP_DEFLATED) as archive:
    for path in sorted(files):
        archive.write(path, path.relative_to(component))
print(f"{target} ({manifest['version']})")
