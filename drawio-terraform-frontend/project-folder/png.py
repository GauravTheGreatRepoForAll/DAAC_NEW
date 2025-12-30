import os
from openai import AzureOpenAI

client = AzureOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["AZURE_OPENAI_KEY"],
    api_version="2024-06-01"
)

response = client.chat.completions.create(
    model=os.environ["AZURE_OPENAI_DEPLOYMENT"],  # Vision enabled deployment
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Convert this architecture diagram into Terraform IaC for Azure."},
                {"type": "image_url", "image_url": {"url": "file:///home/Solutionadminuser/desiacterra/design.png"}}
            ]
        }
    ],
    max_tokens=2000
)

print(response.choices[0].message.content)
