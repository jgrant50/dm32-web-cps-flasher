#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Install the published editor in the website shell. Run in the sync job's disposable checkout."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import bluetooth_cps

ROOT = Path(__file__).resolve().parents[1]
# What generator/p25_data.py adds to the site's DM-32 entry for the P25 Phase 2 preset. The packaged editor, built by the
# firmware release, does not carry it, so the board definition check leaves it out of the site's side.
PHASE2_NOTE = " The P25 Phase 2 preset adds experimental TDMA reception on P25T channels; RF interoperability remains unverified."
# These tests need the site's flasher, board catalogs and installed editor digest.
# Run them on the assembled site before the sync job can commit it.
SITE_ONLY_TESTS = (
    "custom-modes.test.mjs", "extended-radio.test.mjs",
    "phase2-flasher.test.mjs", "backup-and-cable.test.mjs",
    "backup-recovery.test.mjs", "loader-entry.test.mjs",
)
CATALOG = re.compile(r'(<script type="application/json" id="i18n">)(.*?)(</script>)', re.S)
ENTRY = re.compile(r'(<script type="module" src="(?:\.\./)+)static/(?:cps/[a-f0-9]{64}/)?js/editor/app\.js(?:\?v=[^"]+)?("></script>)')
PAGES = ("en/codeplug/index.html",)


def packaged_radios_match(packaged, site_radios):
    """The package's DM-32 entry is the site's. Old packages list the DM-32 alone; newer ones add a DM-36 editor entry
    ({id, name, codeplug}), which this DM-32-only site leaves out: the editor reads the site's own data/radios.json."""
    site = editor_radios(site_radios)
    dm32 = [r for r in site["radios"] if r["id"] == "dm32"]
    rows = packaged.get("radios", [])
    others = rows[1:]
    return (dict(packaged, radios=rows[:1]) == dict(site, radios=dm32) and len(others) <= 1 and
            all(r.get("id") == "dm36" and set(r) <= {"id", "name", "codeplug"} for r in others))


def editor_radios(site_radios):
    """The site's radio catalog as the packaged editor knows it: without the Phase 2 preset p25_data.py adds."""
    out = json.loads(json.dumps(site_radios))
    for radio in out["radios"]:
        if "config" in radio:
            radio["config"].pop("p25-phase2", None)
        if radio["id"] == "dm32":
            radio["support"] = radio["support"].removesuffix(PHASE2_NOTE)
    return out


def editor_page(path, packaged, digest):
    html = (ROOT / path).read_text(encoding="utf-8")
    if len(CATALOG.findall(html)) != 1 or len(CATALOG.findall(packaged)) != 1:
        raise ValueError(f"Missing or ambiguous translations in {path}")
    strings = json.loads(CATALOG.search(html)[2])
    strings.update(json.loads(CATALOG.search(packaged)[2]))
    # The editor bundled with DM32 firmware only mentions that model's cable.
    language = "en" if path.startswith("en/") else "es"
    site_strings = json.loads((ROOT / f"generator/i18n/{language}.json").read_bytes())
    strings["editor.connect.none"] = site_strings["editor.connect.none"]
    strings.update(bluetooth_cps.strings(language))
    # Keep a translation containing '<' inside the JSON script.
    encoded = json.dumps(strings, ensure_ascii=False).replace("<", r"\u003c")
    html = CATALOG.sub(lambda m: m[1] + encoded + m[3], html)
    html, count = ENTRY.subn(lambda m: f"{m[1]}static/cps/{digest}/js/editor/app.js?v={digest[:10]}{m[2]}", html)
    if count != 1:
        raise ValueError(f"Expected one editor entry point in {path}")
    return html


def install(archive, version, digest):
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != f"sha256:{actual}":
        raise ValueError("CPS ZIP does not match the GitHub release asset digest")
    published = json.loads((ROOT / "data/releases.json").read_text())["releases"][0]
    if published["version"] != version:
        raise ValueError(f"CPS {version} and site firmware {published['version']} differ")

    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        with ZipFile(archive) as z:
            bundled = json.loads(z.read("data/releases.json"))["releases"][0]
            if (bundled["version"], bundled["sha256"]) != (version, published["sha256"]):
                raise ValueError("CPS catalog and the site firmware binary are from different releases")
            if len(set(z.namelist())) != len(z.infolist()):
                raise ValueError("Duplicate file in CPS archive")
            for name in z.namelist():
                if not name.startswith("static/js/") or name.endswith("/"):
                    continue
                rel = PurePosixPath(name)
                if ".." in rel.parts or "\\" in name:
                    raise ValueError(f"Invalid module path: {name}")
                target = stage / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
            if not (stage / "static/js/editor/app.js").is_file():
                raise ValueError("Missing CPS entry point")
            # Compare the package's board definition against the site's authoritative map
            packaged_radios = json.loads(z.read("data/radios.json"))
            catalog = ROOT / "data/radios.json"
            if not packaged_radios_match(packaged_radios, json.loads(catalog.read_bytes())):
                raise ValueError("Packaged CPS board definition differs from the site; review before publishing")
            packaged_pages = {}
            for path in PAGES:
                original = z.read(path).decode("utf-8")
                packaged_pages[path] = original
                (stage / path).parent.mkdir(parents=True, exist_ok=True)
                (stage / path).write_text(bluetooth_cps.translated(original, "en" if path.startswith("en/") else "es"), encoding="utf-8")

        editor_digest = bluetooth_cps.apply(stage)
        pages = {path: editor_page(path, original, editor_digest) for path, original in packaged_pages.items()}

        # Run the site's regressions against the exact module bytes going online.
        (stage / "data").mkdir()
        shutil.copy(catalog, stage / "data")
        shutil.copytree(ROOT / "tests", stage / "tests", ignore=shutil.ignore_patterns("__pycache__", *SITE_ONLY_TESTS))
        pin = "optional-read-pin.test.mjs"
        shutil.copy(ROOT / "generator" / pin, stage / "tests" / pin)
        shutil.copy(ROOT / "generator/bluetooth-cps.test.mjs", stage / "tests/bluetooth-cps.test.mjs")
        subprocess.run(["node", "--test", *sorted((stage / "tests").glob("*.test.mjs"))], cwd=stage, check=True)

        dest = ROOT / "static/cps" / editor_digest
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copytree(stage / "static/js", dest / "js", dirs_exist_ok=True)
        for path, html in pages.items():
            (ROOT / path).write_text(html, encoding="utf-8")
        for previous in dest.parent.iterdir():
            if previous != dest and re.fullmatch("[0-9a-f]{64}", previous.name) and previous.is_dir():
                shutil.rmtree(previous)
    state = {"version": version, "digest": digest, "editor_digest": f"sha256:{editor_digest}", "overlays": bluetooth_cps.OVERLAYS}
    (ROOT / "data/cps-release.json").write_text(json.dumps(state, indent=2) + "\n")
    subprocess.run(["node", "--test", *(ROOT / "tests" / name for name in SITE_ONLY_TESTS)], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("version")
    parser.add_argument("digest")
    args = parser.parse_args()
    install(args.archive, args.version, args.digest)
