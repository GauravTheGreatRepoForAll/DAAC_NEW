import xml.etree.ElementTree as ET

drawio_xml_path = "sample design test2.drawio.xml"
main_tf_path = "main.tf"
variables_tf_path = "variables.tf"

PROVIDER = '''terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}
'''

# Initialize blocks
vpcs = []
subnets = []
ec2s = []
variables = {
    'variable "region" {\n  description = "AWS region"\n  default     = "us-east-1"\n}\n'
}

# Parse the drawio XML
tree = ET.parse(drawio_xml_path)
root = tree.getroot()

def clean_label(val):
    return val.lower().replace("<br>", " ").strip() if val else ""

for elem in root.iter("mxCell"):
    label = clean_label(elem.attrib.get("value", ""))
    style = elem.attrib.get("style", "")
    # VPC
    if "vpc" in label:
        vpcs.append(f'''resource "aws_vpc" "main" {{
  cidr_block = var.vpc_cidr
}}\n''')
        variables.add('variable "vpc_cidr" {\n  description = "CIDR for the VPC"\n  default     = "10.0.0.0/16"\n}\n')
    # Subnet
    elif "subnet" in label:
        subnet_name = label.replace(" ", "_")
        subnets.append(f'''resource "aws_subnet" "{subnet_name}" {{
  vpc_id            = aws_vpc.main.id
  cidr_block        = var.{subnet_name}_cidr
  availability_zone = var.availability_zone
}}\n''')
        variables.add(f'''variable "{subnet_name}_cidr" {{
  description = "CIDR block for {label}"
  default     = "10.0.1.0/24"
}}\n''')
        variables.add('variable "availability_zone" {\n  description = "AZ for subnet"\n  default     = "us-east-1a"\n}\n')
    # EC2
    elif "aws_ec2" in label or ("ec2" in label and "aws" in style):
        ec2s.append(f'''resource "aws_instance" "main" {{
  ami           = var.ami
  instance_type = var.instance_type
  subnet_id     = aws_subnet.private_subnet.id
  tags = {{
    Name = "DrawioEC2"
  }}
}}\n''')
        variables.add('variable "ami" {\n  description = "AMI ID"\n  default     = "ami-033b95fb8079dc481"\n}\n')
        variables.add('variable "instance_type" {\n  description = "EC2 Instance type"\n  default     = "t2.micro"\n}\n')

# Write main.tf
with open(main_tf_path, "w") as f:
    f.write(PROVIDER)
    for v in vpcs:
        f.write("\n"+v)
    for s in subnets:
        f.write("\n"+s)
    for e in ec2s:
        f.write("\n"+e)

# Write variables.tf
with open(variables_tf_path, "w") as f:
    for v in variables:
        f.write(v + "\n")

print("main.tf and variables.tf generated. Edit defaults as required.")


from flask import Flask, request, jsonify
import os
import subprocess

app = Flask(__name__)

UPLOAD_FOLDER = "./uploads"
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Adjust this function to integrate or invoke your conversion code/script
def convert_drawio_to_terraform(drawio_path):
    # Option 1: If your code is all in python, import and call directly
    # Option 2: If it's a standalone script, run as subprocess
    # Replace with: subprocess.run(["python3", "xmltoterraformscript.py", drawio_path], check=True)
    
    # For this example, assume the script reads the file from default name
    os.system(f"cp \"{drawio_path}\" diagram.xml")
    os.system("python3 xmltoterraformscript.py")

@app.route('/convert', methods=['POST'])
def upload_and_convert():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)

    # Convert uploaded file
    convert_drawio_to_terraform(file_path)

    # Read generated main.tf and variables.tf (ensure your script creates them in root or specify paths)
    try:
        with open("main.tf", "r") as f:
            main_tf = f.read()
        with open("variables.tf", "r") as f:
            variables_tf = f.read()
    except Exception as e:
        return jsonify({'error': f"Error reading output files: {e}"}), 500

    return jsonify({
        "main_tf": main_tf,
        "variables_tf": variables_tf
    })

if __name__ == '__main__':
    app.run(debug=True)
