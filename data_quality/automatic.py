from dataclasses import replace

from data_quality.guards import generate_tenant_guards
from data_quality.schema import (
    QualityCheck,
    discover_configs,
    validate_identifier,
)
from scripts.pipeline_config import load_models


def generate_model_checks(database, table, metadata):
    tenant = metadata["tenant_column"]
    primary_key = metadata["primary_key"]
    references = metadata.get("references", {})

    checks = generate_tenant_guards(
        database=database,
        table=table,
        tenant_column=tenant,
        primary_key=primary_key,
    )

    # Every component of the business key must be present.
    for column in primary_key:
        validate_identifier(column, "primary key column")

        if column == tenant:
            continue

        checks.append(QualityCheck(
            database=database,
            table=table,
            name=f"auto_{column}_required",
            check_type="null_check",
            severity="ERROR",
            parameters={"column": column},
        ))

    # Generate tenant-aware relationship checks.
    for column, reference in references.items():
        generated = generate_tenant_guards(
            database=database,
            table=table,
            tenant_column=tenant,
            primary_key=primary_key,
            entity_column=column,
            reference_table=reference,
        )

        checks.append(replace(
            generated[-1],
            name=f"auto_{column}_tenant_integrity",
        ))

    return checks


def check_signature(check):
    params = dict(check.parameters)

    if check.check_type == "unique_key":
        params["columns"] = tuple(sorted(params["columns"]))

    if check.check_type == "cross_tenant_check":
        params.setdefault(
            "reference_entity_column", params["entity_column"]
        )
        params.setdefault(
            "reference_tenant_column", params["tenant_column"]
        )
        params.setdefault(
            "processing_date_column", "processing_date"
        )
        params.setdefault(
            "reference_date_column", "processing_date"
        )

    for key, value in params.items():
        if isinstance(value, list):
            params[key] = tuple(value)

    return (
        check.database,
        check.table,
        check.check_type,
        tuple(sorted(params.items())),
    )


def merge_checks(explicit, generated):
    merged = list(explicit)
    signatures = {
        check_signature(check): i
        for i, check in enumerate(merged)
    }

    for check in generated:
        signature = check_signature(check)

        if signature in signatures:
            index = signatures[signature]

            # Explicit rules cannot weaken mandatory safeguards.
            if check.severity == "ERROR":
                merged[index] = replace(
                    merged[index], severity="ERROR"
                )

            continue

        signatures[signature] = len(merged)
        merged.append(check)

    identities = [
        (check.database, check.table, check.name)
        for check in merged
    ]

    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate quality check identities")

    return merged


def discover_automatic_checks(config_dir):
    explicit = discover_configs(config_dir)
    generated = []

    for filename in ("silver_sql.yaml", "silver_python.yaml"):
        for name, model in load_models(filename).items():
            generated.extend(generate_model_checks(
                database="wealth_management",
                table=f"silver_{name}",
                metadata=model["quality"],
            ))


    for filename in ("silver_sql.yaml", "silver_python.yaml"):
        for name, model in load_models(filename).items():
            metadata = model["quality"]

            generated.append(QualityCheck(
                database="wealth_management",
                table=f"silver_{name}",
                name="auto_source_reconciliation",
                check_type="row_count_reconciliation",
                severity="ERROR",
                parameters={
                    "source_table": metadata["source_table"],
                    "columns": metadata["primary_key"],
                    "required_columns":
                        metadata["required_source_columns"],
                },
            ))

    return merge_checks(explicit, generated)
