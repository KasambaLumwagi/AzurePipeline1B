# Azure Pipeline Stages Explanation

This document details the logic, transformations, and storage strategies for each stage in the 1 Billion Row Pipeline.

## 1. Bronze Layer (Ingestion & Generation)
**Script:** `src/notebooks/generate_synthetic_data.py`

*   **Goal:** Efficiently generate 1 billion records of raw data and land it in the data lake.
*   **Process:**
    *   **Generation:** Uses PySpark to generate a range of 1 billion integers (`id`).
    *   **Synthetic Data:** Uses Spark's built-in functions (`element_at`, `rand`) with static arrays (Names, Cities, Domains) to randomly assign attributes to each ID. This is much faster than Python UDFs.
    *   **Schema:** `user_id`, `first_name`, `last_name`, `dob`, `signup_date`, `is_active`, `credit_score`, `city`, `state`, `email`.
*   **Output:**
    *   **Format:** Parquet (Raw). Parquet is chosen for high-speed massive writes.
    *   **Location:** `abfss://.../bronze/raw_people`
    *   **Partitioning:** None (Flat write for maximum write throughput).

## 2. Silver Layer (Processing & Enriched)
**Script:** `src/notebooks/process_billion_rows.py`

*   **Goal:** Clean, deduplicate, and optimize the raw data for high-performance querying.
*   **Process:**
    *   **Deduplication:** Removes duplicate `user_id`s to ensure uniqueness.
    *   **Transformations:**
        *   `full_name`: Concatenates First and Last name (Title cased).
        *   `email_hash`: SHA-256 hash of the email (common for privacy-preserving analytics or PII joining).
        *   `age`: Calculates detailed age from `dob`.
        *   `partitions`: Extracts `signup_year` and `signup_month` for physical file partitioning.
*   **Output:**
    *   **Format:** **Delta Lake**. Delta provides ACID transactions, versioning, and performance features.
    *   **Location:** `abfss://.../silver/individuals`
    *   **Optimization:**
        *   **Partitioning:** By `signup_year` + `signup_month` (Faster time-based queries).
        *   **Z-Ordering:** `OPTIMIZE ... ZORDER BY (user_id, email_hash)`. This co-locates related data in the same files, making "Find User by ID" queries up to 100x faster by skipping irrelevant files.

## 3. Gold Layer (Aggregations & Business Logic)
**Script:** `src/notebooks/create_gold_aggregates.py`

*   **Goal:** Produce pre-aggregated views for reporting (Power BI, Dashboards) without scanning billions of rows every time.
*   **Aggregations:**
    1.  **Location Stats:**
        *   Grouping: `state`, `city`
        *   Metrics: User count, Average Credit Score, Average Age.
        *   Uses: Geographic heatmaps, regional demographics.
    2.  **Credit Score Analysis:**
        *   **Bucketing:** Creates "Credit Bands" (Excellent/Good/Fair/Poor) and "Age Groups" (18-24, 25-34, etc.).
        *   Grouping: `age_group`, `credit_band`
        *   Metrics: Active vs Inactive users, Distribution of risk.
*   **Output:**
    *   **Format:** Delta Lake (Overwrite mode).
    *   **Location:**
        *   `abfss://.../gold/user_stats_by_location`
        *   `abfss://.../gold/credit_score_analysis`
