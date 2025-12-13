# Azure 1 Billion Row Pipeline: Technical Whitepaper

**Project**: End-to-End Azure Data Engineering Pipeline
**Scale**: 1,000,000,000 (1 Billion) Records
**Architecture**: Medallion (Bronze → Silver → Gold)

---

## 1. Executive Summary
This project demonstrates the capability to engineer, process, and visualize massive datasets using cloud-native technologies. The core objective was to generate a synthetic dataset of 1 billion user records, process and enriched it using Spark on Azure Databricks, and serve aggregated insights via a Power BI dashboard.

## 2. Technology Stack

### Cloud & Infrastructure
*   **Azure Resource Manager**: Cloud provider.
*   **Terraform (HCL)**: Infrastructure as Code (IaC) for reproducible deployments.
*   **Azure Data Lake Storage Gen2 (ADLS)**: Massive scale hierarchical storage.
*   **Azure Databricks**: Managed Spark environment for distributed compute.

### Compute & Software
*   **Apache Spark (PySpark)**: The distributed processing engine.
*   **Delta Lake**: Open-source storage layer that brings ACID transactions to Apache Spark.
*   **Python**: Primary scripting language.

### Visualization
*   **Power BI Desktop**: Business Intelligence tool for reporting.

---

## 3. Phase I: Infrastructure as Code (Terraform)
**Tool Used:** Terraform
**File:** `terraform/main.tf`

The entire environment was provisioned using code, ensuring consistent state management (saved in `terraform.tfstate`).

### Key Resources Provisioned:
1.  **`azurerm_resource_group`**: A logical container (`rg-azure-pipeline`) for all resources.
2.  **`azurerm_storage_account`**:
    *   **Sku**: Standard_LRS (Locally Redundant Storage).
    *   **Feature**: `is_hns_enabled = true` (Hierarchical Namespace). This transforms a standard Blob Object Store into a real File System (ADLS Gen2), essential for Big Data performance.
3.  **`azurerm_databricks_workspace`**:
    *   **Sku**: Standard.
    *   Served as the compute plane for running Spark jobs.

---

## 4. Phase II: The Data Pipeline (Medallion Architecture)
**Orchestration:** Databricks Notebooks

### Stage 1: Bronze Layer (Ingestion/Generation)
**Script**: `src/notebooks/generate_synthetic_data.py`
**Goal**: Create 1 billion raw records efficiently.

**Technical Challenges & Solutions**:
*   **Performance**: Generating 1B rows using Python loops is impossible.
*   **Solution**: used native Spark functions (`spark.range`) to parallelize generation across the cluster.
*   **Vectorized Logic**: Instead of Python UDFs (which cause serialization overhead), we used Spark SQL expressions (`element_at`, `rand`, `lit`) to create synthetic data (names, emails, cities) entirely within the JVM.
*   **Output**: Parquet files stored in `abfss://.../bronze/raw_people`.

### Stage 2: Silver Layer (Refinement)
**Script**: `src/notebooks/process_billion_rows.py`
**Goal**: Clean, deduplicate, and schema enforcement.

**Key Transformations**:
*   **Deduplication**: `dropDuplicates(["user_id"])` ensured data integrity.
*   **Hashing**: `sha2(col("email"), 256)` used to anonoymize PII (Personally Identifiable Information).
*   **Delta Lake**: Data written in Delta format to enable versioning and ACID compliance.

**Optimization (Crucial for 1B Rows)**:
*   **Partitioning**: Data partitioned by `signup_year` and `signup_month`.
*   **Z-Ordering**: `OPTIMIZE ... ZORDER BY (user_id)` was run. This technique physically co-locates related data in the same files, allowing the engine to skip 90%+ of files during queries.

### Stage 3: Gold Layer (Aggregation)
**Script**: `src/notebooks/create_gold_aggregates.py`
**Goal**: Business-level aggregates ready for reporting.

**Aggregations**:
*   **Logic**: `groupBy("state", "city")` and `groupBy("age_group", "credit_band")`.
*   **Metastore Registration**: Unlike previous steps, this stage used `.saveAsTable(...)`. This registers the Delta files as tables in the **Hive Metastore**, making them discoverable by external tools like Power BI.

---

## 5. Phase III: Connectivity & Power BI
**Tool**: Power BI Desktop (DirectQuery)

Connecting a local visualization tool to a secured cloud cluster involved overcoming specific authentication hurdles.

### Authentication & Security
1.  **Access Keys**: We utilized the Storage Account Access Key to authenticate Spark with ADLS Gen2.
2.  **Cluster Configuration Fix**:
    *   *Issue*: Power BI failed with `Invalid configuration value` because it connects to the *Cluster*, not the *Notebook session*.
    *   *Fix*: We updated the **Cluster Spark Config** globally with `fs.azure.account.key.<account>.dfs.core.windows.net <key>`.
3.  **Personal Access Token (PAT)**: Generated in Databricks settings to secure the JDBC connection from Power BI.

### Visualization Implementation
*   **Map Visual**: Leveraged the `user_stats_by_location` table. Using the "Size" property mapped to `user_count` allowed us to immediately visualize user density hubs (NY, CA, TX).
*   **Analytical Charts**: Bar charts visualizing Credit Score distributions across age brackets provided business risk insights.

---

## 6. Summary of Orchestration
The entire workflow moves data seamlessly from code (Terraform) -> Generation (Spark) -> Storage (ADLS) -> Intelligence (Power BI), representing a modern, scalable Data Engineering lifecycle.
