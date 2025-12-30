import os
from openai import AzureOpenAI

client = AzureOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["AZURE_OPENAI_KEY"],
    api_version="2024-06-01"
)

with open("azure-architecture-sample.drawio.xml", "r") as f:
    design_xml = f.read()

response = client.chat.completions.create(
    model=os.environ["AZURE_OPENAI_DEPLOYMENT"],  # GPT-4o or GPT-4.1 vision
    messages=[
        {"role": "system", "content": "You are an assistant that converts cloud architecture diagrams into Terraform IaC."},
        {"role": "user", "content": f"Here is my draw.io XML design:\n{design_xml}\nPlease generate full Terraform IaC code for Azure resources based on this."}
    ],
    max_tokens=2000
)

full_response = ""
for choice in response.choices:
    if hasattr(choice, "message") and choice.message:
        full_response += choice.message.content

# Create upload directory if it doesn't exist
os.makedirs("upload", exist_ok=True)

# Write the output to upload/output.tf
with open("upload/output.tf", "w") as f:
    f.write(full_response)
print("Terraform IaC code written to upload/output.tf")