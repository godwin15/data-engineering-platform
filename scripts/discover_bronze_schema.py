import argparse
from pathlib import Path

import pyarrow as pa
import pyarrow.orc as orc
import yaml


def clickhouse_type(dtype):
    if pa.types.is_string(dtype) or pa.types.is_large_string(dtype):
        return "String"
    if pa.types.is_signed_integer(dtype):
        return f"Int{dtype.bit_width}"
    if pa.types.is_unsigned_integer(dtype):
        return f"UInt{dtype.bit_width}"
    if pa.types.is_float32(dtype):
        return "Float32"
    if pa.types.is_float64(dtype):
        return "Float64"
    if pa.types.is_boolean(dtype):
        return "Bool"
    if pa.types.is_date(dtype):
        return "Date"
    if pa.types.is_timestamp(dtype):
        return "DateTime64(9)"
    if pa.types.is_decimal(dtype):
        return f"Decimal({dtype.precision}, {dtype.scale})"

    raise ValueError(f"Unsupported Arrow type: {dtype}")


def discover_schema(file_path, table_name):
    schema = orc.ORCFile(file_path).schema

    columns = []

    for field in schema:
        dtype = clickhouse_type(field.type)

        if field.nullable:
            dtype = f"Nullable({dtype})"

        columns.append({
            "name": field.name,
            "type": dtype,
        })

    return {
        "table": f"bronze_{table_name}",
        "database": "wealth_management",
        "format": "ORC",
        "source": {
            "sample_file": Path(file_path).name,
            "path": (
                f"s3://<bucket>/{table_name}/"
                "organisation_id=*/processing_date=*/*.orc"
            ),
        },
        "partition_columns": [
            {"name": "organisation_id", "type": "String"},
            {"name": "processing_date", "type": "String"},
        ],
        "columns": columns,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate draft Bronze YAML from an ORC file"
    )

    parser.add_argument("file")
    parser.add_argument("--table", required=True)
    parser.add_argument("--output")

    args = parser.parse_args()

    config = discover_schema(args.file, args.table)
    result = yaml.safe_dump(config, sort_keys=False)

    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(result)
        print(f"PASS: Configuration generated at {path}")
    else:
        print(result)


if __name__ == "__main__":
    main()
