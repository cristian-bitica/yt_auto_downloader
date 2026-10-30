"""Project-specific acceptance entrypoint generator.

Reads parsed Gherkin IR JSON files (produced by the APS `gherkin-parser`
tool) and emits pytest test modules under a generated directory. Generated
tests are kept separate from unit tests and must not be hand-edited; rerun
this generator instead.

Usage:
    python -m acceptance.generate_tests <ir-dir> <output-dir>
"""

import json
import re
import sys
from pathlib import Path


def _slugify(name):
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()
    return slug or "scenario"


def _substitute(text, example):
    for key, value in example.items():
        text = text.replace(f"<{key}>", str(value))
    return text


def _render_steps(steps, example):
    rendered = []
    for step_data in steps:
        rendered.append(
            {
                "keyword": step_data["keyword"],
                "text": _substitute(step_data["text"], example),
            }
        )
    return rendered


def _generate_module_source(feature):
    lines = [
        '"""Generated acceptance tests for feature {!r}.'.format(feature["name"]),
        "",
        "DO NOT EDIT BY HAND. Regenerate with acceptance/generate_tests.py.",
        '"""',
        "",
        "from acceptance.steps import run_scenario",
        "",
    ]
    for scenario in feature["scenarios"]:
        examples = scenario.get("examples") or [{}]
        for index, example in enumerate(examples, start=1):
            steps = _render_steps(scenario["steps"], example)
            fn_name = "test_" + _slugify(scenario["name"])
            if len(examples) > 1:
                fn_name += f"_{index}"
            lines.append(f"def {fn_name}():")
            lines.append("    run_scenario(")
            lines.append(f"        {steps!r}")
            lines.append("    )")
            lines.append("")
    return "\n".join(lines) + "\n"


def generate(ir_dir, output_dir):
    ir_dir = Path(ir_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "__init__.py").touch()

    generated = []
    for ir_path in sorted(ir_dir.glob("*.json")):
        feature = json.loads(ir_path.read_text())
        module_source = _generate_module_source(feature)
        module_name = f"test_{_slugify(feature['name'])}.py"
        (output_dir / module_name).write_text(module_source)
        generated.append(module_name)
    return generated


def main(argv):
    if len(argv) != 3:
        print(f"usage: {argv[0]} <ir-dir> <output-dir>", file=sys.stderr)
        return 2
    generated = generate(argv[1], argv[2])
    for name in generated:
        print(f"generated {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
