from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, avg, round, desc, expr, when
)
from delta.tables import *

# Initialize Spark
spark = SparkSession.builder.appName("BillionPeopleGoldAggregator").getOrCreate()

# Paths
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

SILVER_PATH = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/silver/individuals"
GOLD_PATH_LOCTATION = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/gold/user_stats_by_location"
GOLD_PATH_CREDIT = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/gold/credit_score_analysis"

def create_gold_layer():
    print(f"Reading Silver data from {SILVER_PATH}...")
    
    # Read Silver Delta Table
    silver_df = spark.read.format("delta").load(SILVER_PATH)
    
    # --- Aggregation 1: User Distribution by Location ---
    print("Calculating User Statistics by Location...")
    location_stats_df = silver_df.groupBy("state", "city") \
        .agg(
            count("user_id").alias("user_count"),
            round(avg("credit_score"), 1).alias("avg_credit_score"),
            round(avg("age"), 1).alias("avg_age")
        ) \
        .orderBy(desc("user_count"))
        
    print(f"Writing Location Stats to {GOLD_PATH_LOCTATION}...")
    location_stats_df.write \
        .format("delta") \
        .mode("overwrite") \
        .save(GOLD_PATH_LOCTATION)
        
    # --- Aggregation 2: Credit Score Bands & Activity ---
    # Create Age Buckets and Credit Score Bands
    print("Calculating Credit Score Analysis...")
    
    credit_analysis_df = silver_df \
        .withColumn("age_group", 
            when(col("age") < 25, "18-24")
            .when(col("age") < 35, "25-34")
            .when(col("age") < 50, "35-49")
            .otherwise("50+")
        ) \
        .withColumn("credit_band", 
            when(col("credit_score") >= 720, "Excellent")
            .when(col("credit_score") >= 690, "Good")
            .when(col("credit_score") >= 630, "Fair")
            .otherwise("Poor")
        ) \
        .groupBy("age_group", "credit_band") \
        .agg(
            count("user_id").alias("total_users"),
            count(when(col("is_active") == True, 1)).alias("active_users"),
            round(avg("credit_score"), 1).alias("actual_avg_score")
        ) \
        .orderBy("age_group", desc("credit_band"))

    print(f"Writing Credit Score Analysis to {GOLD_PATH_CREDIT}...")
    credit_analysis_df.write \
        .format("delta") \
        .mode("overwrite") \
        .save(GOLD_PATH_CREDIT)

    print("Gold layer processing complete.")

if __name__ == "__main__":
    create_gold_layer()
