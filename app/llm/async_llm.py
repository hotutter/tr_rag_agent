from conf import settings
from openai import AsyncOpenAI

client = AsyncOpenAI(base_url=settings.base_url,
                     api_key=settings.api_key)


async def chat(query, history=[], system_prompt="You are a helpful assistant."):
    stream = await client.chat.completions.create(
        model=settings.model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            *history,
            {"role": "user", "content": query}
        ],
        stream=True
    )
    return stream
