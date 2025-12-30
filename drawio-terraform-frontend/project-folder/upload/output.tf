```hcl
terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
  required_version = ">= 1.1.0"
}

provider "azurerm" {
  features {}
}

# Resource Group
resource "azurerm_resource_group" "corp_india_poc" {
  name     = "corp-india-poc"
  location = "East US"  # Please change location as needed
}

# Virtual Network
resource "azurerm_virtual_network" "main_vnet" {
  name                = "main-vnet"
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  location            = azurerm_resource_group.corp_india_poc.location
  address_space       = ["10.0.0.0/16"]
}

# Subnets
resource "azurerm_subnet" "private_subnet" {
  name                 = "private-subnet"
  resource_group_name  = azurerm_resource_group.corp_india_poc.name
  virtual_network_name = azurerm_virtual_network.main_vnet.name
  address_prefixes     = ["10.0.1.0/24"]
}

resource "azurerm_subnet" "db_subnet" {
  name                 = "db-subnet"
  resource_group_name  = azurerm_resource_group.corp_india_poc.name
  virtual_network_name = azurerm_virtual_network.main_vnet.name
  address_prefixes     = ["10.0.2.0/24"]
}

# Network Security Group for private subnet (optional, inferred from style)
resource "azurerm_network_security_group" "private_subnet_nsg" {
  name                = "private-subnet-nsg"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name

  security_rule {
    name                       = "AllowInternal"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "VirtualNetwork"
  }
}

resource "azurerm_subnet_network_security_group_association" "private_subnet_assoc" {
  subnet_id                 = azurerm_subnet.private_subnet.id
  network_security_group_id = azurerm_network_security_group.private_subnet_nsg.id
}

# Virtual Machine in private subnet
resource "azurerm_network_interface" "vm_nic" {
  name                = "vm-nic"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name

  ip_configuration {
    name                          = "primary"
    subnet_id                     = azurerm_subnet.private_subnet.id
    private_ip_address_allocation = "Dynamic"
  }
}

resource "azurerm_linux_virtual_machine" "vm" {
  name                = "vm-instance"
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  location            = azurerm_resource_group.corp_india_poc.location
  size                = "Standard_B1s"
  admin_username      = "azureuser"
  network_interface_ids = [
    azurerm_network_interface.vm_nic.id,
  ]

  admin_ssh_key {
    username   = "azureuser"
    public_key = file("~/.ssh/id_rsa.pub") # Update path accordingly
  }

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "Standard_LRS"
  }

  source_image_reference {
    publisher = "Canonical"
    offer     = "UbuntuServer"
    sku       = "18.04-LTS"
    version   = "latest"
  }
}

# Application Gateway
resource "azurerm_public_ip" "appgw_public_ip" {
  name                = "appgw-public-ip"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  allocation_method   = "Static"
  sku                 = "Standard"
}

resource "azurerm_application_gateway" "appgw" {
  name                = "appgw"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  sku {
    name     = "Standard_v2"
    tier     = "Standard_v2"
    capacity = 1
  }

  gateway_ip_configuration {
    name      = "appgw-ip-config"
    subnet_id = azurerm_subnet.private_subnet.id
  }

  frontend_port {
    name = "frontendPort"
    port = 80
  }

  frontend_ip_configuration {
    name                 = "appgw-frontend-ip"
    public_ip_address_id = azurerm_public_ip.appgw_public_ip.id
  }

  backend_address_pool {
    name = "appgw-backend-pool"
  }

  backend_http_settings {
    name                  = "appgw-backend-http-settings"
    cookie_based_affinity = "Disabled"
    port                  = 80
    protocol              = "Http"
    pick_host_name_from_backend_address = false
    probe_enabled         = true
  }

  http_listener {
    name                           = "appgw-http-listener"
    frontend_ip_configuration_name = "appgw-frontend-ip"
    frontend_port_name             = "frontendPort"
    protocol                       = "Http"
  }

  request_routing_rule {
    name                       = "rule1"
    rule_type                  = "Basic"
    http_listener_name         = "appgw-http-listener"
    backend_address_pool_name  = "appgw-backend-pool"
    backend_http_settings_name = "appgw-backend-http-settings"
  }

  tags = {
    environment = "corp-india-poc"
  }
}

# Web App in resource group (within group container)
resource "azurerm_app_service_plan" "webapp_plan" {
  name                = "webapp-service-plan"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  kind                = "App"
  sku {
    tier = "Basic"
    size = "B1"
  }
}

resource "azurerm_app_service" "webapp" {
  name                = "webapp"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  app_service_plan_id = azurerm_app_service_plan.webapp_plan.id

  site_config {
    http2_enabled = true
  }

  https_only = true
}

# Azure SQL Database in "db subnet" group container
resource "azurerm_sql_server" "sqlserver" {
  name                         = "poc-sqlserver"
  resource_group_name          = azurerm_resource_group.corp_india_poc.name
  location                     = azurerm_resource_group.corp_india_poc.location
  version                      = "12.0"
  administrator_login          = "sqladminuser"
  administrator_login_password = "P@ssword1234!" # Change to secure password
  public_network_access_enabled = false
}

# Private endpoint for SQL Server in db subnet (from diagram private endpoints connected to db subnet)
resource "azurerm_private_endpoint" "sql_private_endpoint" {
  name                = "sql-private-endpoint"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  subnet_id           = azurerm_subnet.db_subnet.id

  private_service_connection {
    name                           = "sql-priv-service-connection"
    private_connection_resource_id = azurerm_sql_server.sqlserver.id
    subresource_names              = ["sqlServer"]
    is_manual_connection           = false
  }
}

resource "azurerm_sql_database" "sqldb" {
  name                = "pocdb"
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  location            = azurerm_resource_group.corp_india_poc.location
  server_name         = azurerm_sql_server.sqlserver.name
  sku_name            = "Basic"
  max_size_gb         = 2
  requested_service_objective_name = "Basic"
}

# Private Endpoint for Web App (two private endpoints connected - one likely for webapp)
resource "azurerm_private_endpoint" "webapp_private_endpoint" {
  name                = "webapp-private-endpoint"
  location            = azurerm_resource_group.corp_india_poc.location
  resource_group_name = azurerm_resource_group.corp_india_poc.name
  subnet_id           = azurerm_subnet.private_subnet.id

  private_service_connection {
    name                           = "webapp-priv-service-connection"
    private_connection_resource_id = azurerm_app_service.webapp.id
    subresource_names              = ["