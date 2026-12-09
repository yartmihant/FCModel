"""Generate or check the portable calling signatures of selected public classes."""
import argparse
import inspect
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ("FC_MODEL_LLM_CONTEXT.md", "FC_MODEL_API_INDEX_TLDR.md", "LLM_API_INDEX_FC_MODEL.json")
SPEC = "FC_INPUT_FORMAT.md"


def canonical(name):
    return ROOT / "docs" / name if name == SPEC else ROOT / name


def signature(method):
    sig = inspect.signature(method)
    params = [p.replace(annotation=inspect.Parameter.empty) for p in sig.parameters.values()
              if p.name not in ("self", "cls")]
    return str(sig.replace(parameters=params, return_annotation=inspect.Signature.empty))


def index():
    import fc_model

    classes = {}
    for name in fc_model.__all__:
        cls = getattr(fc_model, name)
        if not inspect.isclass(cls) or issubclass(cls, dict) or cls.__module__.split(".")[0] != "fc_model":
            continue
        attributes = set(cls.__dict__.get("__annotations__", {}))
        methods = {}
        for member_name, descriptor in vars(cls).items():
            if isinstance(descriptor, property):
                attributes.add(member_name)
            elif not member_name.startswith("_") or member_name in ("__iter__", "__getitem__", "__len__"):
                method = getattr(cls, member_name)
                if callable(method):
                    methods[member_name] = signature(method)
        classes[name] = {"constructor": signature(cls), "fields": sorted(attributes), "methods": methods}
    return {
        "version": (ROOT / "VERSION").read_text().strip(),
        "scope": "Public domain classes from fc_model.__all__, declared fields, properties, "
                 "public methods and selected container operations. Signatures show call parameters "
                 "and defaults without annotations. Constants and TypedDict schemas are omitted.",
        "classes": classes,
        "effects": {"FCModel.compress": "Mutates IDs and their supported references in place. "
                   "Volume targets follow element IDs. Point target coordinates are preserved."},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the index and package copies")
    args = parser.parse_args()
    output = canonical(DOCS[-1])
    expected = json.dumps(index(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.write:
        output.write_text(expected, encoding="utf-8")
    if json.loads(output.read_text(encoding="utf-8")) != json.loads(expected):
        raise SystemExit("API index differs: run PYTHONPATH=src python tools/api_index.py --write")
    for name in (*DOCS, SPEC):
        dest = ROOT / "src/fc_model" / name
        content = canonical(name).read_bytes()
        if args.write:
            dest.write_bytes(content)
        if dest.read_bytes() != content:
            raise SystemExit("Stale package copy: " + name)


if __name__ == "__main__":
    main()
