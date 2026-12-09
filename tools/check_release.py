"""Run from a checkout with build, twine, pytest and numpy installed."""
import argparse
import hashlib
from functools import lru_cache
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile
from email.parser import BytesParser
from pathlib import Path
from http.client import IncompleteRead
from urllib.error import URLError
from urllib.request import Request, urlopen

from api_index import DOCS, ROOT, SPEC, canonical

RECIPES = ("material", "connectivity", "block", "restraint", "compress")
README = (ROOT / "README.md").read_text(encoding="utf-8")
TLDR = canonical("FC_MODEL_API_INDEX_TLDR.md").read_text(encoding="utf-8")
VERSION = (ROOT / "VERSION").read_text().strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(args, cwd, source=False):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONOPTIMIZE", None)
    if source:
        env["PYTHONPATH"] = str(ROOT / "src")
    subprocess.run([str(x) for x in args], cwd=cwd, env=env, check=True)


def links(doc):
    return re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)", doc)


def blocks(doc, language):
    return re.findall(r"^```" + language + r"\n(.*?)^```$", doc, re.M | re.S)


@lru_cache(maxsize=None)
def http_read(url, full=False):
    request = Request(url, headers={"User-Agent": "fc-model-release-check"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=40) as response:
                return response.read() if full else response.read(1)
        except (URLError, TimeoutError, IncompleteRead):
            if attempt == 2:
                raise
    raise RuntimeError("Could not read " + url)


def check_links():
    urls = set()
    for path in [ROOT / "README.md", canonical(DOCS[0]), canonical(DOCS[1]), canonical(SPEC)]:
        for target in links(path.read_text(encoding="utf-8")):
            if target.startswith("https://"):
                urls.add(target)
            else:
                require((path.parent / target).is_file(), "Broken link in %s: %s" % (path, target))
    fixture_url, = [url for url in urls if url.endswith("/simple_cube.fc")]
    require("curl -fL %s -o simple_cube.fc" % fixture_url in README,
            "The README download command must fetch the linked fixture")
    fixture = http_read(fixture_url, full=True)
    require(fixture == (ROOT / "tests/data/simple_cube.fc").read_bytes(), "Public cube differs")
    for url in sorted(urls - {fixture_url}):
        require(http_read(url), "Empty document: " + url)
    return fixture


def run_snippets(python, directory, source=False):
    for doc in (README, TLDR):
        snippets = blocks(doc, "python")
        require(snippets, "Expected runnable Python in the reader documentation")
        for code in snippets:
            run([python, "-c", code], directory, source)


def run_recipes(python, directory, source=False):
    for recipe in RECIPES:
        fixture = "simple_cube.fc" if recipe == "material" else "sparse.fc"
        command = "python -m fc_model.examples.%s %s output/%s.fc" % (recipe, fixture, recipe)
        require("`" + command + "`" in README, "Recipe command missing from README: " + recipe)
        args = shlex.split(command)[1:]
        if source:
            # Run the same files from their repository location before packaging.
            args[1] = "examples." + recipe
        run([python, *args], directory, source)
        print("PASS", recipe, flush=True)


def verify_metadata(raw):
    metadata = BytesParser().parsebytes(raw)
    require(metadata["Version"] == VERSION, "Wrong distribution version")
    mapping = dict(entry.split(", ", 1) for entry in metadata.get_all("Project-URL", []))
    for label in ("Source", "Documentation"):
        url = mapping[label]
        require(url.startswith("https://github.com/yartmihant/FCModel/") and http_read(url),
                "Invalid project URL: " + label)


def verify_files(read, prefix):
    for name in (*DOCS, SPEC):
        raw = read(prefix + name)
        require(raw and raw == canonical(name).read_bytes(), "Missing or stale " + name)
    index = json.loads(read(prefix + DOCS[-1]))
    require(index["version"] == VERSION and "compress" in index["classes"]["FCModel"]["methods"],
            "Invalid packaged API index")
    marker = read(prefix + "py.typed")
    require(marker and marker == (ROOT / "src/fc_model/py.typed").read_bytes(), "py.typed")


def verify_wheel(wheel):
    with zipfile.ZipFile(wheel) as archive:
        verify_files(archive.read, "fc_model/")
        meta, = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        verify_metadata(archive.read(meta))
        expected = {}
        for folder, prefix in [(ROOT / "src/fc_model", "fc_model/"), (ROOT / "examples", "fc_model/examples/")]:
            for path in folder.iterdir():
                if path.is_file() and (path.suffix in (".py", ".md", ".fc", ".json") or path.name == "py.typed"):
                    expected[prefix + path.name] = path
        packaged = {name for name in archive.namelist() if name.startswith("fc_model/") and not name.endswith("/")}
        require(set(expected) == packaged, "Unexpected wheel inventory: " + str(packaged ^ set(expected)))
        for name, path in expected.items():
            require(archive.read(name) == path.read_bytes(), "Stale file in wheel: " + name)


def verify_sdist(sdist, directory):
    with tarfile.open(sdist) as archive:
        top, = {name.split("/")[0] for name in archive.getnames()}
        def read(name):
            stream = archive.extractfile(top + "/" + name)
            if stream is None:
                raise ValueError("Missing file in sdist: " + name)
            with stream:
                return stream.read()
        verify_files(read, "src/fc_model/")
        verify_metadata(read("PKG-INFO"))
        for name in (*DOCS, SPEC):
            path = canonical(name)
            require(read(path.relative_to(ROOT).as_posix()) == path.read_bytes(), name)
        # Extract regular files from this local build. Never follow archive links.
        for member in archive:
            require(member.isdir() or member.isfile(), "Unexpected archive member: " + member.name)
            dest = (directory / member.name).resolve()
            require(directory in dest.parents, "Path outside extraction directory")
            if member.isfile():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(read(dest.relative_to(directory / top).as_posix()))
    return directory / top


def install_and_check(wheel, directory, quick_only=False):
    directory.mkdir()
    venv.EnvBuilder(with_pip=True).create(directory / "env")
    python = directory / "env" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run([python, "-I", "-m", "pip", "--disable-pip-version-check", "install", wheel], directory)
    run([python, "-I", "-c", """
from importlib.metadata import version
from importlib.resources import read_binary
from pathlib import Path
import fc_model, hashlib, json, sys, sysconfig
assert version('fc-model') == sys.argv[1]
assert Path(fc_model.__file__).resolve().parent == Path(sysconfig.get_path('purelib')) / 'fc_model'
for name, digest in json.loads(sys.argv[2]).items():
    assert hashlib.sha256(read_binary('fc_model', name)).hexdigest() == digest
""", VERSION, json.dumps({n: hashlib.sha256(canonical(n).read_bytes()).hexdigest()
                          for n in (*DOCS, SPEC)})], directory)
    shutil.copyfile(directory.parent / "simple_cube.fc", directory / "simple_cube.fc")
    for command in blocks(README, "bash"):
        if command.startswith("python -c "):
            run([python, *shlex.split(command)[1:]], directory)
    help_command, = blocks(TLDR, "bash")
    require(help_command in blocks(README, "bash"), "Installed help commands differ")
    run_snippets(python, directory)
    if quick_only:
        run([python, "-I", "-m", "fc_model.examples.material", "simple_cube.fc", "quick.fc"], directory)
    else:
        run_recipes(python, directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, help="copy verified artifacts into an empty directory")
    args = parser.parse_args()
    if args.outdir:
        args.outdir.mkdir(parents=True, exist_ok=True)
        require(not any(args.outdir.iterdir()), "Output directory must be empty")
    if not __debug__:
        raise SystemExit("Run the release check without Python optimization")
    with tempfile.TemporaryDirectory(prefix="fc-model-release-") as tmp:
        directory = Path(tmp).resolve()
        require(ROOT != directory and ROOT not in directory.parents, "Use a temporary directory outside checkout")
        python = sys.executable
        run([python, ROOT / "tools/api_index.py"], ROOT, source=True)
        run([python, "-m", "pytest", "tests", "-q"], ROOT, source=True)
        (directory / "simple_cube.fc").write_bytes(check_links())
        shutil.copytree(ROOT / "examples", directory / "examples", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "examples/sparse.fc", directory / "sparse.fc")
        run_snippets(python, directory, source=True)
        run_recipes(python, directory, source=True)

        dist = directory / "dist"
        run([python, "-m", "build", "--sdist", "--wheel", "--outdir", dist, ROOT], directory)
        wheel, = dist.glob("*.whl")
        sdist, = dist.glob("*.tar.gz")
        run([python, "-m", "twine", "check", "--strict", wheel, sdist], directory)
        verify_wheel(wheel)
        source = verify_sdist(sdist, directory / "unpacked")
        install_and_check(wheel, directory / "from-wheel")

        rebuilt = directory / "rebuilt"
        run([python, "-m", "build", "--wheel", "--outdir", rebuilt, source], directory)
        wheel2, = rebuilt.glob("*.whl")
        verify_wheel(wheel2)
        run([python, "-m", "twine", "check", "--strict", wheel2], directory)
        install_and_check(wheel2, directory / "from-sdist", quick_only=True)
        if args.outdir:
            for artifact in (wheel, sdist):
                shutil.copyfile(artifact, args.outdir / artifact.name)
        print("PASS fc-model %s: checkout, wheel, sdist and rebuilt wheel" % VERSION)


if __name__ == "__main__":
    main()
