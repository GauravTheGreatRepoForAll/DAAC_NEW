from openai import AzureOpenAI
import os

# Client setup
client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)

# Request to Azure OpenAI
response = client.chat.completions.create(
    model=os.getenv("AZURE_OPENAI_DEPLOYMENT"),   # e.g. gpt-4o or gpt-35-turbo
    messages=[
        {"role": "system", "content": "You are a helpful assistant for Terraform IaC."},
        {"role": "user", "content": "Generate Terraform code for an Azure VNet with 2 subnets."}
    ],
    max_tokens=100
)

full_response = ""
for choice in response.choices:
    if hasattr(choice, "message") and choice.message:
        full_response += choice.message.content

print(full_response)


with open("output.tf", "w") as f:
    f.write(full_response)
