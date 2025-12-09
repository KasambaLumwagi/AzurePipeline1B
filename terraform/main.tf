terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
}

variable "prefix" {
  default = "data1b"
}

variable "location" {
  default = "East US"
}

# 1. Resource Group
resource "azurerm_resource_group" "rg" {
  name     = "${var.prefix}-rg"
  location = var.location
}

# 2. Storage Account (ADLS Gen2)
resource "azurerm_storage_account" "sa" {
  name                     = "${var.prefix}sa"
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
