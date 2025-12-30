import xml.etree.ElementTree as ET
import re
import os

RESOURCE_MAP = {
    "resource group": {
        "type": "azurerm_resource_group",
        "attrs": {
            "name": {"type": "string", "default": "rg-example"},
            "location": {"type": "string", "default": "eastus"}
        },
    },
    "virtual network": {
        "type": "azurerm_virtual_network",
        "attrs": {
            "name": {"type": "string", "default": "vnet1"},
            "address_space": {"type": "list(string)", "default": ["10.0.0.0/16"]},
            "location": {"type": "string", "default": "eastus"},
            "resource_group_name": {"type": "string", "default": "rg-example"}
        },
    },
    "subnet": {
        "type": "azurerm_subnet",
        "attrs": {
            "name": {"type": "string", "default": "subnet1"},
            "resource_group_name": {"type": "string", "default": "rg-example"},
            "virtual_network_name": {"type": "string", "default": "vnet1"},
            "address_prefixes": {"type": "list(string)", "default": ["10.0.1.0/24"]}
        }
    },
    "linux web app": {
        "type": "azurerm_linux_web_app",
        "attrs": {
            "name": {"type": "string", "default": "webapp1"},
            "location": {"type": "string", "default": "eastus"},
            "resource_group_name": {"type": "string", "default": "rg-example"},
            "service_plan_id": {"type": "string", "default": "my-appserviceplan-id"}
        },
        "required_blocks": [
            {
                "name": "site_config",
                "content": "    # add your site config options here\n"
            }
        ]
    },
    "app service plan": {
        "type": "azurerm_app_service_plan",
        "attrs": {
            "name": {"type": "string", "default": "my-appserviceplan"},
            "location": {"type": "string", "default": "eastus"},
            "resource_group_name": {"type": "string", "default": "rg-example"},
            "sku_name": {"type": "string", "default": "P1v2"},
            "os_type": {"type": "string", "default": "Linux"}
        }
    },
    "mssql database": {
        "type": "azurerm_mssql_database",
        "attrs": {
            "name": {"type": "string", "default": "sqldb1"},
            "server_id": {"type": "string", "default": "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-example/providers/Microsoft.Sql/servers/sqlserver-example"}
        }
    },
    "log analytics": {
        "type": "azurerm_log_analytics_workspace",
        "attrs": {
            "name": {"type": "string", "default": "law1"},
            "location": {"type": "string", "default": "eastus"},
            "resource_group_name": {"type": "string", "default": "rg-example"},
            "sku": {"type": "string", "default": "PerGB2018"},
            "retention_in_days": {"type": "number", "default": 30}
        }
    },
    "monitor log profile": {
        "type": "azurerm_monitor_log_profile",
        "attrs": {
            "name": {"type": "string", "default": "logprofile1"},
            "locations": {"type": "set(string)", "default": ["eastus"]},
            "categories": {"type": "set(string)", "default": ["Action"]},
        },
        "required_blocks": [
            {
                "name": "retention_policy",
                "content": "    enabled = true\n    days    = 7\n"
            }
        ]
    }
    # Add more Azure resources as needed.
}

def sanitize(label):
    return re.sub(r'\W+', '_', label.strip().lower())

def parse_drawio(xml_file):
    tree = ET.parse(xml_file)
    root = tree.getroot()
    diagram = root.find('.//diagram')
    resources = []
    for cell in diagram.findall('.//mxCell'):
        if cell.attrib.get('vertex') == '1':
            label = cell.attrib.get('value', '').replace('<br>', ' ').strip().lower()
            for key, meta in RESOURCE_MAP.items():
                if key in label:
                    tf_name = sanitize(label or key)
                    resources.append({"meta": meta, "tf_name": tf_name, "label": label or key})
    return resources

def tf_type_to_default_string(type_, default_):
    # Render default values that are lists/sets/numbers/strings properly
    if type_ == "number":
        return str(default_)
    if type_ in ("list(string)", "set(string)"):
        values = ",".join([f'"{x}"' for x in default_])
        return f"[{values}]"
    return f'"{default_}"'

def generate_main_tf(resources):
    blocks = []
    for r in resources:
        m, tf_name = r["meta"], r["tf_name"]
        block = [f'resource "{m["type"]}" "{tf_name}" {{']
        for attr, param in m["attrs"].items():
            block.append(f'  {attr} = var.{tf_name}_{attr}')
        for reqblock in m.get("required_blocks", []):
            block.append(f'  {reqblock["name"]} {{\n{reqblock["content"]}  }}')
        block.append('}\n')
        blocks.append("\n".join(block))
    return "\n".join(blocks)

def generate_variables_tf(resources):
    seen = set()
    blocks = []
    for r in resources:
        tf_name, m = r["tf_name"], r["meta"]
        for attr, param in m["attrs"].items():
            var = f'{tf_name}_{attr}'
            if var not in seen:
                seen.add(var)
                typ = param["type"]
                default_str = tf_type_to_default_string(typ, param["default"])
                blocks.append(f'variable "{var}" {{\n  type = {typ}\n  default = {default_str}\n}}\n')
    return "\n".join(blocks)

if __name__ == "__main__":
    xml_input = "azure-architecture-sample.drawio.xml"    # Change as needed
    upload_folder = "upload"            # Output directory
    os.makedirs(upload_folder, exist_ok=True)
    resources = parse_drawio(xml_input)
    with open(os.path.join(upload_folder, "main.tf"), "w") as f:
        f.write(generate_main_tf(resources))
    with open(os.path.join(upload_folder, "variables.tf"), "w") as f:
        f.write(generate_variables_tf(resources))
    print(f"\nTerraform files written to '{upload_folder}/main.tf' and '{upload_folder}/variables.tf'.\n"
          f"Test with 'terraform init' and 'terraform plan'.\n")
