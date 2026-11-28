# Lineage Validation Demonstration

Synthetic anomalies for validation testing.

- Red: unresolved reference
- Orange: duplicate declaration or missing DAG
- Yellow: orphaned output

```mermaid
flowchart LR
    T0["bronze_accounts"]
    T1["bronze_advisors"]
    T2["bronze_clients"]
    T3["bronze_fees"]
    T4["bronze_holdings"]
    T5["bronze_portfolios"]
    T6["bronze_securities"]
    T7["bronze_statements"]
    T8["bronze_trades"]
    T9["bronze_transactions"]
    T10["gold_account_activity"]
    T11["gold_portfolio_holdings"]
    T12["gold_statement_summary"]
    T13["missing_source_demo"]
    T14["silver_accounts"]
    T15["silver_advisors"]
    T16["silver_clients"]
    T17["silver_fees"]
    T18["silver_holdings"]
    T19["silver_orphan_demo"]
    T20["silver_portfolios"]
    T21["silver_securities"]
    T22["silver_statements"]
    T23["silver_trades"]
    T24["silver_transactions"]
    T0 --> T14
    T1 --> T15
    T2 --> T16
    T3 --> T17
    T4 --> T18
    T5 --> T20
    T6 --> T21
    T7 --> T22
    T8 --> T23
    T9 --> T24
    T13 --> T19
    T14 --> T10
    T17 --> T10
    T18 --> T11
    T20 --> T11
    T21 --> T11
    T22 --> T12
    T23 --> T10
    T24 --> T10
    style T2 fill:#f97316,color:#111,stroke:#333
    style T13 fill:#ef4444,color:#111,stroke:#333
    style T16 fill:#eab308,color:#111,stroke:#333
    style T15 fill:#eab308,color:#111,stroke:#333
    style T19 fill:#f97316,color:#111,stroke:#333
    style T19 fill:#eab308,color:#111,stroke:#333
```

## Detected anomalies

- **duplicate_declaration**: wealth_management.bronze_clients — 2 declarations
- **missing_reference**: wealth_management.missing_source_demo — wealth_management.missing_source_demo -> wealth_management.silver_orphan_demo
- **orphan_output**: wealth_management.silver_clients — No downstream consumer
- **orphan_output**: wealth_management.silver_advisors — No downstream consumer
- **missing_dag**: wealth_management.silver_orphan_demo — No associated pipeline DAG
- **orphan_output**: wealth_management.silver_orphan_demo — No downstream consumer
