from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, rand, floor, date_sub, current_date, 
    element_at, lit, concat, lower, array, expr, when
)

# Initialize Spark Session
spark = SparkSession.builder.appName("BillionRowPeopleGenerator").getOrCreate()

# --- Configuration via Widgets ---
try:
    dbutils.widgets.text("storage_account", "data1bsa3qee6k")
    dbutils.widgets.text("container", "datalake")
except NameError:
    # Local fallback or if dbutils is not available
    print("dbutils not available, using default variables or environment variables.")
    class DBUtilsMock:
        def widgets(self): pass
    
    # Simple mock for local testing if needed, ordinarily would just fail or use env vars
    pass

# storage_account = dbutils.widgets.get("storage_account") # Logic below handles local/dbutils check better
# For simplicity in this edit, assuming running on Databricks:
try:
    STORAGE_ACCOUNT = dbutils.widgets.get("storage_account")
    CONTAINER = dbutils.widgets.get("container")
except:
    STORAGE_ACCOUNT = "data1bsa3qee6k"
    CONTAINER = "datalake"

# --- Authentication (Required for accessing ADLS Gen2) ---
# Recommended: Use Databricks Secrets
# ACCESS_KEY = dbutils.secrets.get(scope="mysecrets", key="adls-key")

# Temporary Hardcoded Key for Debugging (DO NOT COMMIT ACTUAL KEYS)
# ACCESS_KEY = "paste_key_here_for_local_debugging"
ACCESS_KEY = dbutils.secrets.get(scope="mysecrets", key="adls-key") if "dbutils" in locals() else "YOUR_ACCESS_KEY_HERE"

spark.conf.set(f"fs.azure.account.auth.type.{STORAGE_ACCOUNT}.dfs.core.windows.net", "SharedKey")
spark.conf.set(f"fs.azure.account.key.{STORAGE_ACCOUNT}.dfs.core.windows.net", ACCESS_KEY)
# Also set for blob to prevent driver confusion
spark.conf.set(f"fs.azure.account.key.{STORAGE_ACCOUNT}.blob.core.windows.net", ACCESS_KEY)

print(f"Configured access for: {STORAGE_ACCOUNT}")

NUM_ROWS = 1000 * 1000 * 1000  # 1 Billion
NUM_PARTITIONS = 2000          # Higher parallelism for heavy generation
STORAGE_PATH = f"abfss://{CONTAINER}@{STORAGE_ACCOUNT}.dfs.core.windows.net/bronze/raw_people"

# --- Static Data for Realism (Native Spark arrays are faster than Python UDFs) ---
FIRST_NAMES = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David", "Elizabeth",
               "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen",
               "Christopher", "Nancy", "Daniel", "Lisa", "Matthew", "Margaret", "Anthony", "Betty", "Mark", "Sandra"]
LAST_NAMES =  ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
               "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
               "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson"]
DOMAINS =     ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "example.org", "test.net"]
CITIES =      ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose"]
STATES =      ["NY", "CA", "IL", "TX", "AZ", "PA", "TX", "CA", "TX", "CA"]

def generate_people_data():
    print(f"Generating {NUM_ROWS} individual records...")
    
    # 1. Backbones
    df = spark.range(0, NUM_ROWS, 1, NUM_PARTITIONS)
    
    # 2. Create Column Expressions for random selection
    # We use element_at and rand() to pick from arrays efficiently
    
    # Convert python lists to Spark Column Arrays
    first_names_col = array(*[lit(x) for x in FIRST_NAMES])
    last_names_col = array(*[lit(x) for x in LAST_NAMES])
    domains_col = array(*[lit(x) for x in DOMAINS])
    cities_col = array(*[lit(x) for x in CITIES])
    states_col = array(*[lit(x) for x in STATES])
    
    # Random Index Generators
    # Note: element_at is 1-based index
    rand_idx_fn = (floor(rand() * len(FIRST_NAMES)) + 1).cast("int")
    rand_idx_ln = (floor(rand() * len(LAST_NAMES)) + 1).cast("int")
    rand_idx_dom = (floor(rand() * len(DOMAINS)) + 1).cast("int")
    rand_idx_city = (floor(rand() * len(CITIES)) + 1).cast("int")
    
    # 3. Build the DataFrame
    people_df = df.select(
        col("id").alias("user_id"),
        
        # Name
        element_at(first_names_col, rand_idx_fn).alias("first_name"),
        element_at(last_names_col, rand_idx_ln).alias("last_name"),
        
        # Date of Birth (Random date in last 60 years)
        date_sub(current_date(), (floor(rand() * (60 * 365)) + (18 * 365)).cast("int")).alias("dob"),
        
        # Metadata
        date_sub(current_date(), (floor(rand() * 1000)).cast("int")).alias("signup_date"),
        (rand() > 0.5).alias("is_active"),
        (rand() * 1000).cast("int").alias("credit_score"),
        
        # Location (Correlated City/State ideally, but randomization for simplicity here)
        # To strictly correlate, we would use a Struct array or Join, but simplistic for speed:
        element_at(cities_col, rand_idx_city).alias("city"),
        element_at(states_col, rand_idx_city).alias("state") # Re-using same index to vaguely match city-state if lists aligned
    )

    # 4. Derived Columns (Email based on names)
    # Adding email in a second pass to use the generated first/last names
    final_df = people_df.withColumn(
        "email", 
        concat(lower(col("first_name")), lit("."), lower(col("last_name")), lit("@"), 
               element_at(domains_col, rand_idx_dom))
    )

    # 5. Write to Data Lake
    # Partitioning by signup_year can help write distribution, but often for raw generated data 
    # we just dump flat Parquet to Bronze to be as fast as possible.
    print(f"Writing synthetic people data to {STORAGE_PATH}...")
    
    final_df.write \
        .mode("overwrite") \
        .format("parquet") \
        .save(STORAGE_PATH)

    print("Generation complete.")

if __name__ == "__main__":
    generate_people_data()
