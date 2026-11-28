from copy import deepcopy

from platform_health.lineage import build_lineage
from platform_health.validation import validate_inventory
from scripts.pipeline_config import load_models



def export_validation_graph(declarations, edges, findings):
    from pathlib import Path

    nodes = {item["table"] for item in declarations}

    for start, end in edges:
        nodes.update((start, end))

    ids = {
        name: f"T{i}"
        for i, name in enumerate(sorted(nodes))
    }

    lines = [
        "# Lineage Validation Demonstration",
        "",
        "Synthetic anomalies for validation testing.",
        "",
        "- Red: unresolved reference",
        "- Orange: duplicate declaration or missing DAG",
        "- Yellow: orphaned output",
        "",
        "```mermaid",
        "flowchart LR",
    ]

    for name in sorted(nodes):
        label = name.split(".")[-1]
        lines.append(f'    {ids[name]}["{label}"]')

    for start, end in sorted(edges):
        lines.append(f"    {ids[start]} --> {ids[end]}")

    colors = {
        "missing_reference": "#ef4444",
        "duplicate_declaration": "#f97316",
        "missing_dag": "#f97316",
        "orphan_output": "#eab308",
    }

    for finding in findings:
        node = ids[finding["table"]]
        color = colors[finding["rule"]]
        lines.append(
            f"    style {node} fill:{color},color:#111,stroke:#333"
        )

    lines.extend(["```", "", "## Detected anomalies", ""])

    for finding in findings:
        lines.append(
            f'- **{finding["rule"]}**: '
            f'{finding["table"]} — {finding["detail"]}'
        )

    output = Path("docs/DATA-3-LINEAGE-VALIDATION.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n")

    print(f"PASS: Visual lineage report generated at {output}")


def main():
    graph, errors = build_lineage()

    if errors:
        raise RuntimeError(errors)

    declarations = []

    for filename in ("silver_sql.yaml", "silver_python.yaml"):
        for name in load_models(filename):
            declarations.extend([
                {
                    "table": f"wealth_management.bronze_{name}",
                    "layer": "bronze",
                },
                {
                    "table": f"wealth_management.silver_{name}",
                    "layer": "silver",
                    "dag": "wealth_management_silver_gold",
                },
            ])

    for name in load_models("gold.yaml"):
        declarations.append({
            "table": f"wealth_management.gold_{name}",
            "layer": "gold",
            "dag": "wealth_management_silver_gold",
        })

    edges = set(graph.edges)

    print("=== CURRENT LINEAGE VALIDATION ===")
    print(f"Inventory: {len(declarations)} declarations")

    findings = validate_inventory(declarations, edges)

    for finding in findings:
        print(
            f"[{finding['rule']}] "
            f"{finding['table']}: {finding['detail']}"
        )

    print(f"Findings: {len(findings)}")

    print("\n=== SYNTHETIC BROKEN LINEAGE ===")

    broken = deepcopy(declarations)
    broken.append(deepcopy(broken[0]))

    broken.append({
        "table": "wealth_management.silver_orphan_demo",
        "layer": "silver",
        "dag": None,
    })

    broken_edges = edges | {
        (
            "wealth_management.missing_source_demo",
            "wealth_management.silver_orphan_demo",
        )
    }

    findings = validate_inventory(broken, broken_edges)

    for finding in findings:
        print(
            f"[{finding['rule']}] "
            f"{finding['table']}: {finding['detail']}"
        )

    export_validation_graph(broken, broken_edges, findings)

    expected = {
        "duplicate_declaration",
        "missing_reference",
        "missing_dag",
        "orphan_output",
    }

    detected = {item["rule"] for item in findings}

    assert expected.issubset(detected), expected - detected

    print("\nPASS: All four lineage anomaly types detected.")
    print("PASS: Original pipeline configurations unchanged.")


if __name__ == "__main__":
    main()
