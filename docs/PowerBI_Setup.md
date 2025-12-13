# Connecting Power BI to Azure Databricks

Follow these steps to visualize your Gold Layer data (`user_stats`, `credit_scores`) in Power BI.

## 1. Prerequisites
*   **Power BI Desktop** installed on your local machine.
*   The **Databricks Cluster** must be **Running**.

## 2. Get Connection Details
1.  Open your **Azure Databricks Workspace**.
2.  Navigate to **Compute** -> Click on your cluster.
3.  Scroll down to **Advanced Options** -> **JDBC/ODBC**.
4.  Note down the following:
    *   **Server Hostname**: (e.g., `adb-123456789.12.azuredatabricks.net`)
    *   **HTTP Path**: (e.g., `sql/protocolv1/o/12345/12345`)

## 3. Generate Access Token (PAT)
1.  In Databricks, click your **Username** (top right) -> **User Settings**.
2.  Go to **Developer** -> **Access Tokens** -> **Manage**.
3.  Click **Generate New Token**.
4.  Name it "PowerBI" and copy the token immediately (you won't see it again).

## 4. Connect in Power BI
1.  Open Power BI Desktop.
2.  Click **Get Data** -> **More...** -> Search for **"Azure Databricks"**.
3.  Enter the connection details:
    *   **Server Hostname**: Paste from Step 2.
    *   **HTTP Path**: Paste from Step 2.
    *   **Data Connectivity Mode**: Select **DirectQuery** (recommended for large live data) or **Import**.
4.  Click **OK**.
5.  **Authentication**:
    *   Select **Personal Access Token**.
    *   Paste the token from Step 3.
    *   Click **Connect**.

## 5. Select Data
1.  In the **Navigator** window, expand:
    *   `hive_metastore` (or `spark_catalog` if using Unity Catalog).
    *   `default` (or your specific schema if you created one).
2.  Select the **Gold Tables**:
    *   `user_stats_by_location` (Note: Ensure you ran the code to register these as tables, or load from ADLS directly)
    *   *Note: If tables don't appear in the Navigator, use "Get Data -> Azure Data Lake Gen2" and point to the Gold path defined in your script (`abfss://.../gold/...`).*
    
### Recommended Visuals
*   **Map**: Drag `City` and `State` to Location, and `user_count` to Bubble Size.
*   **Bar Chart**: `credit_band` on X-axis, `total_users` on Y-axis.
