terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
    databricks = {
      source = "databricks/databricks"
      version = "~> 1.0"
    }
    random = {
      source = "hashicorp/random"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id = "5e6f7781-2884-41f2-af4a-3852ef146e26"
}

variable "prefix" {
  default = "data1b"
}

variable "location" {
  default = "East US"
}

resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

# 1. Resource Group
resource "azurerm_resource_group" "rg" {
  name     = "${var.prefix}-rg"
  location = var.location
}

# 2. Storage Account (ADLS Gen2)
resource "azurerm_storage_account" "sa" {
  name                     = "${var.prefix}sa${random_string.suffix.result}"
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true # Essential for Data Lake Gen2
}

resource "azurerm_storage_data_lake_gen2_filesystem" "fs" {
  name               = "datalake"
  storage_account_id = azurerm_storage_account.sa.id
}

# 3. Azure Databricks Workspace
resource "azurerm_databricks_workspace" "db" {
  name                = "${var.prefix}-db-workspace"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  sku                 = "standard"
}

# 4. Azure Data Factory
resource "azurerm_data_factory" "adf" {
  name                = "${var.prefix}-adf"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
}

output "storage_account_name" {
  value = azurerm_storage_account.sa.name
}

output "databricks_workspace_url" {
  value = azurerm_databricks_workspace.db.workspace_url
}

output "access_key" {
  value     = azurerm_storage_account.sa.primary_access_key
  sensitive = true
}

provider "databricks" {
  host                        = azurerm_databricks_workspace.db.workspace_url
  azure_workspace_resource_id = azurerm_databricks_workspace.db.id
}

# data "databricks_node_type" "smallest" {
#   local_disk = true
# }
# 
# data "databricks_spark_version" "latest_lts" {
#   long_term_support = true
# }

# Interactive Cluster for Debugging
resource "databricks_cluster" "shared_autoscaling" {
  cluster_name            = "Shared Interactive"
  spark_version           = "13.3.x-scala2.12"
  node_type_id            = "Standard_DS3_v2"
  autotermination_minutes = 20

  autoscale {
    min_workers = 1
    max_workers = 3
  }
  
  # Helper for seamless access to ADLS
  spark_conf = {
    "fs.azure.account.key.${azurerm_storage_account.sa.name}.dfs.core.windows.net" = azurerm_storage_account.sa.primary_access_key
  }
}

# --- Notebooks ---
resource "databricks_notebook" "generate" {
  path     = "/Shared/generate_synthetic_data"
  language = "PYTHON"
  source   = "../src/notebooks/generate_synthetic_data.py"
}

resource "databricks_notebook" "process" {
  path     = "/Shared/process_billion_rows"
  language = "PYTHON"
  source   = "../src/notebooks/process_billion_rows.py"
}

resource "databricks_notebook" "gold" {
  path     = "/Shared/create_gold_aggregates"
  language = "PYTHON"
  source   = "../src/notebooks/create_gold_aggregates.py"
}

# --- Pipeline Job ---
resource "databricks_job" "pipeline" {
  name = "Billion Row Processing Pipeline"

  job_cluster {
    job_cluster_key = "pipeline_cluster"
    new_cluster {
      num_workers   = 2
      spark_version = "13.3.x-scala2.12"
      node_type_id  = "Standard_DS3_v2"
      spark_conf = {
        "fs.azure.account.key.${azurerm_storage_account.sa.name}.dfs.core.windows.net" = azurerm_storage_account.sa.primary_access_key
      }
    }
  }

  task {
    task_key = "1_generate_bronze"
    job_cluster_key = "pipeline_cluster"

    notebook_task {
      notebook_path = databricks_notebook.generate.path
      base_parameters = {
        storage_account = azurerm_storage_account.sa.name
        container       = azurerm_storage_data_lake_gen2_filesystem.fs.name
      }
    }
  }

  task {
    task_key = "2_process_silver"
    job_cluster_key = "pipeline_cluster"
    depends_on {
      task_key = "1_generate_bronze"
    }

    notebook_task {
      notebook_path = databricks_notebook.process.path
      base_parameters = {
        storage_account = azurerm_storage_account.sa.name
        container       = azurerm_storage_data_lake_gen2_filesystem.fs.name
      }
    }
  }

  task {
    task_key = "3_aggregate_gold"
    job_cluster_key = "pipeline_cluster"
    depends_on {
      task_key = "2_process_silver"
    }

    notebook_task {
      notebook_path = databricks_notebook.gold.path
      base_parameters = {
        storage_account = azurerm_storage_account.sa.name
        container       = azurerm_storage_data_lake_gen2_filesystem.fs.name
      }
    }
  }
}
