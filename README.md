# Azure Billion-Row Processing Pipeline

## Architecture Overview

This project implements a high-scale data pipeline capable of processing **1+ billion rows** using the **Medallion Architecture** (Bronze resources -> Silver -> Gold).

### Core Components
1.  **Azure Data Lake Storage Gen2 (ADLS)**: Unified storage for raw and processed data.
2.  **Azure Databricks**: Spark-based compute engine for handling massive datasets.
3.  **Azure Data Factory (ADF)**: Orchestration tool to trigger and monitor the pipeline.

### Data Flow
```mermaid
graph LR
    Source[External Data / Generator] -->|Spark| Bronze[(ADLS Gen2 - Bronze)]
    Bronze -->|Databricks Spark| Silver[(ADLS Gen2 - Silver)]
    Silver -->|Databricks Spark| Gold[(ADLS Gen2 - Gold)]
    Gold -->|Serve| Synapse[Azure Synapse / PowerBI]
```

## Strategy for 1 Billion Rows
*   **Format**: Use **Delta Lake** (built on Parquet) for ACID transactions and efficient compression.
*   **Partitioning**: Data is partitioned by high-cardinality columns (e.g., `signup_year`) to skip unnecessary file scanning.
*   **Optimize/Z-Order**: Databricks specific command to co-locate related data for sub-second queries.

---

## Pipeline Stages Detail

### 1. Bronze Layer (Ingestion & Generation)
**Script:** `src/notebooks/generate_synthetic_data.py`

*   **Goal:** Efficiently generate 1 billion records of raw data.
*   **Process:**
    *   Uses PySpark to generate 1 billion unique IDs.
    *   Assigns synthetic attributes (Names, Cities, Domains, Credit Scores) using efficient Spark native functions (`element_at`, `rand`) rather than slow Python UDFs.
*   **Output:**
    *   **Format:** Parquet (Raw)
    *   **Location:** `abfss://.../bronze/raw_people`

### 2. Silver Layer (Processing & Enriched)
**Script:** `src/notebooks/process_billion_rows.py`

*   **Goal:** Clean, deduplicate, and optimize the raw data.
*   **Transforms:**
    *   **Deduplication:** Removes duplicate `user_id`s.
    *   **Hashing:** Creates `email_hash` (SHA-256) for privacy-preserving analytics.
    *   **Derived Columns:** Calculates `age` from DOB, and extracts `signup_year`/`month`.
*   **Output:**
    *   **Format:** **Delta Lake**
    *   **Location:** `abfss://.../silver/individuals`
    *   **Optimization:** Partitioned by `signup_year`, `signup_month`. **Z-Ordered** by `(user_id, email_hash)` for fast lookups.

### 3. Gold Layer (Aggregations & Business Logic)
**Script:** `src/notebooks/create_gold_aggregates.py`

*   **Goal:** Produce pre-aggregated views for ready-to-consume reporting.
*   **Aggregations:**
    1.  **Location Stats**: User count, Avg Credit Score, Avg Age by State/City.
    2.  **Credit Score Analysis**: Distribution of users across Credit Bands (Excellent/Good/Fair/Poor) and Age Groups.
*   **Output:**
    *   **Format:** Delta Lake
    *   **Location:** `gold/user_stats_by_location` & `gold/credit_score_analysis`

---

## Deployment & Execution

### 1. Infrastructure (Terraform)
The `terraform/` directory defines the Azure environment (Resource Group, Storage Account, Databricks Workspace).

```bash
cd terraform
terraform init
terraform apply
```

### 2. Running the Pipeline (Databricks)
1.  **Upload Notebooks**: Push `src/notebooks/*.py` to your Databricks Workspace.
2.  **Configure Auth**: Ensure `ACCESS_KEY` is correctly set in the notebooks (or use Databricks Secrets).
3.  **Run Sequence**:
    *   `generate_synthetic_data.py`
    *   `process_billion_rows.py`
    *   `create_gold_aggregates.py`

## 3. Visualization Results
Here is a view of the final Power BI Dashboard visualizing the 1 Billion records:

![1 Billion Row Dashboard](images/dashboard_screenshot.png)

*   **Left:** Credit Score distribution by Age Group.
*   **Right:** User density heatmap across the USA.

