# Azure Billion-Row Processing Pipeline

## Architecture Overview

This project implements a high-scale data pipeline capable of processing 1+ billion rows using the **Medallion Architecture** (Bronze resources -> Silver -> Gold).

### Core Components
1.  **Azure Data Lake Storage Gen2 (ADLS)**: Unified storage for raw and processed data.
2.  **Azure Databricks**: Spark-based compute engine for handling massive datasets.
3.  **Azure Data Factory (ADF)**: Orchestration tool to trigger and monitor the pipeline.

### Data Flow
```mermaid
graph LR
    Source[External Data] -->|ADF Copy| Bronze[(ADLS Gen2 - Bronze)]
    Bronze -->|Databricks Spark| Silver[(ADLS Gen2 - Silver)]
    Silver -->|Databricks Spark| Gold[(ADLS Gen2 - Gold)]
    Gold -->|Serve| Synapse[Azure Synapse / PowerBI]
```

## Strategy for 1 Billion Rows
*   **Format**: Use **Delta Lake** (built on Parquet) for ACID transactions and efficient compression.
*   **Partitioning**: Data is partitioned by high-cardinality columns (e.g., `Date` or `Region`) to skip unnecessary file scanning.
*   **Optimize/Z-Order**: Databricks specific command to co-locate related data for sub-second queries.
