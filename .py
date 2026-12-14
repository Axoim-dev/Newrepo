from openai import OpenAI

client = OpenAI(
    api_key="VENICE_INFERENCE_KEY_cN7DEg0y8KkFkc5qTQ35S_mnlHyUCEukSqZ_ZSzCrk",
    base_url="https://api.venice.ai/api/v1"
)

response = client.chat.completions.create(
    model="qwen-4-35b-a3b",
    messages=[
        {"role": "user", "content": ""}
    ]
)

print(response.choices[0].message.content)