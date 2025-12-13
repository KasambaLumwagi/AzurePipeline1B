from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, current_timestamp, sha2, initcap, 
    datediff, current_date, round, lit, year, month
)
from delta.tables import *

# Initialize Spark
spark = SparkSession.builder.appName("BillionPeopleProcessor").getOrCreate()

# Paths (Update these with your real storage account)
# Paths
try:
    dbutils.widgets.text("storage_account", "data1bsa3qee6k")
    dbutils.widgets.text("container", "datalake")
    STORAGE_ACCOUNT = dbutils.widgets.get("storage_account")
    CONTAINER = dbutils.widgets.get("container")
except:
    STORAGE_ACCOUNT = "data1bsa3qee6k"
    CONTAINER = "datalake"

# Temporary Hardcoded Key for Debugging (DO NOT COMMIT ACTUAL KEYS)
# ACCESS_KEY = "paste_key_here_for_local_debugging"
ACCESS_KEY = dbutils.secrets.get(scope="mysecrets", key="adls-key") if "dbutils" in locals() else "YOUR_ACCESS_KEY_HERE"

spark.conf.set(f"fs.azure.account.auth.type.{STORAGE_ACCOUNT}.dfs.core.windows.net", "SharedKey")
spark.conf.set(f"fs.azure.account.key.{STORAGE_ACCOUNT}.dfs.core.windows.net", ACCESS_KEY)
spark.conf.set(f"fs.azure.account.key.{STORAGE_ACCOUNT}.blob.core.windows.net", ACCESS_KEY)

BRONZE_PATH = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/bronze/raw_people"
SILVER_PATH = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/silver/individuals"

def process_individuals():
    print(f"Reading raw people data from {BRONZE_PATH}...")
    
    # 1. READ RAW (Parquet)
    df = spark.read.format("parquet").load(BRONZE_PATH)
    
    # 2. TRANSFORMATIONS
    # Real-world logic for processing user data
    silver_df = df \
        .filter(col("user_id").isNotNull()) \
        .dropDuplicates(["user_id"]) \
        .withColumn("full_name", initcap(col("first_name")) + lit(" ") + initcap(col("last_name"))) \
        .withColumn("email_hash", sha2(col("email"), 256)) \
        .withColumn("age", round(datediff(current_date(), col("dob")) / 365.25, 1)) \
        .withColumn("ingestion_ts", current_timestamp()) \
        .withColumn("signup_year", year(col("signup_date"))) \
        .withColumn("signup_month", month(col("signup_date")))

    # Privacy Check: Drop the raw PII if required, or keep it in Silver? 
    # Usually Silver keeps raw but clean, Gold aggregates. 
    # Let's keep PII here but ensured 'email_hash' exists for anonymized analytics.

    # 3. WRITE TO DELTA
    # Partitioning by Year/Month of signup is excellent for time-series / cohorts analysis
    print(f"Writing cleaned data to {SILVER_PATH} (Delta format)...")
    
    silver_df.write \
        .format("delta") \
        .mode("overwrite") \
        .partitionBy("signup_year", "signup_month") \
        .option("overwriteSchema", "true") \
        .save(SILVER_PATH)

    # 4. OPTIMIZE (Z-Order by User ID and Email Hash for lookups)
    # This makes "Find user by ID" or "Find user by Email" queries roughly 100x faster
    print("Running OPTIMIZE ZORDER...")
    spark.sql(f"OPTIMIZE delta.`{SILVER_PATH}` ZORDER BY (user_id, email_hash)")

if __name__ == "__main__":
    process_individuals()
