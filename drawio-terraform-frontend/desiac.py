
# DRAWIO_TF_MAP = {
#     "storage account": "azurerm_storage_account",
#     "virtual machine": "azurerm_virtual_machine",
#     "resource group": "azurerm_resource_group",
# }

# import requests, xml.etree.ElementTree as ET

# # 1. Parse Draw.io XML
# tree = ET.parse('azure-architecture-sample.drawio.xml')
# root = tree.getroot()
# # ...extract data from Draw.io nodes...

# # 2. Query Registry
# docs = requests.get("https://registry.terraform.io/v1/providers/hashicorp/azurerm/latest/docs").json()
# # ...logic to match draw.io nodes to docs keys...

# # 3. Write Terraform (.tf) code
# with open('main.tf', 'w') as tf:
#     tf.write('resource "azurerm_resource_group" "example" {\n  name = "example-rg"\n}\n')
# # The above is an example; in practice you'll template this from your mapping!

DRAWIO_TF_MAP = {
    "resource group":         "azurerm_resource_group",
    "virtual network":        "azurerm_virtual_network",
    "subnet":                 "azurerm_subnet",
    "network interface":      "azurerm_network_interface",
    "public ip":              "azurerm_public_ip",
    "network security group": "azurerm_network_security_group",
    "route table":            "azurerm_route_table",
    "storage account":        "azurerm_storage_account",
    "storage container":      "azurerm_storage_container",
    "linux vm":               "azurerm_linux_virtual_machine",
    "windows vm":             "azurerm_windows_virtual_machine",
    "app service plan":       "azurerm_app_service_plan",
    "app service":            "azurerm_app_service",
    "sql server":             "azurerm_mssql_server",
    "sql database":           "azurerm_mssql_database",
    "key vault":              "azurerm_key_vault",
    "key vault secret":       "azurerm_key_vault_secret",
    "load balancer":          "azurerm_lb",
    "application gateway":    "azurerm_application_gateway",
    "aks cluster":            "azurerm_kubernetes_cluster",
    "web app":                "azurerm_web_app",
    "cosmosdb account":       "azurerm_cosmosdb_account",
    "function app":           "azurerm_function_app",
    # ...add all others as needed
}


import xml.etree.ElementTree as ET

tree = ET.parse('azure-architecture-sample.drawio.xml')
root = tree.getroot()

resources = []
for cell in root.iter('mxCell'):
    label = cell.attrib.get('value', '').strip().lower()
    tf_type = DRAWIO_TF_MAP.get(label)
    if tf_type:
        # Custom logic to set resource name + minimal arguments
        resources.append((tf_type, label.replace(" ", "_"), {}))

def render_tf_resource(resource_type, name, arguments):
    code = f'resource "{resource_type}" "{name}" {{\n'
    for arg, val in arguments.items():
        code += f'  {arg} = "{val}"\n'
    code += '}\n'
    return code      


with open('main.tf', 'w') as tf:
    for tf_type, name, args in resources:
        tf.write(render_tf_resource(tf_type, name, args))
