import requests
response = requests.get("https://registry.terraform.io/v1/providers/hashicorp/azurerm/latest/docs")
# Or to fetch module info:
mod_resp = requests.get("https://registry.terraform.io/v1/modules/Azure/aks/azurerm/latest")
