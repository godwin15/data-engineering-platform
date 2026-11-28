from collections import Counter


def validate_inventory(declarations, edges):
    names = [item["table"] for item in declarations]
    inventory = set(names)
    findings = []

    def report(rule, table, detail):
        findings.append({
            "rule": rule,
            "table": table,
            "detail": detail,
        })

    for table, count in sorted(Counter(names).items()):
        if count > 1:
            report(
                "duplicate_declaration",
                table,
                f"{count} declarations",
            )

    for source, target in sorted(edges):
        for table in (source, target):
            if table not in inventory:
                report(
                    "missing_reference",
                    table,
                    f"{source} -> {target}",
                )

    consumed = {source for source, target in edges}

    for item in declarations:
        table = item["table"]
        layer = item["layer"]

        if layer != "bronze" and not item.get("dag"):
            report(
                "missing_dag",
                table,
                "No associated pipeline DAG",
            )

        if layer == "silver" and table not in consumed:
            report(
                "orphan_output",
                table,
                "No downstream consumer",
            )

    return findings
