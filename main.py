import os
from cerebras.cloud.sdk import Cerebras

client = Cerebras(
    api_key=os.environ.get("CEREBRAS_API_KEY"),
)

chat_completion = client.chat.completions.create(
    messages=[
        {
            "role": "user",
            "content": "how to install qwen model into visual studio code?",
        }
],
    model="gpt-oss-120b",
)

print(chat_completion)