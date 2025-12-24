import os
os.environ['CHAINLIT_PORT'] = '8888'
import chainlit as cl, requests, json, asyncio
from chainlit.cli import run_chainlit

API_URL = "http://localhost:8099"


@cl.on_chat_start
async def start():
    await cl.Message("👋 我是泰拉瑞亚智能问答助手").send()
    cl.user_session.set("history", [])


@cl.on_message
async def handle_msg(message: cl.Message):
    msg = cl.Message("")
    await msg.send()

    history = cl.user_session.get("history", [])
    response = requests.post(f"{API_URL}/api/query/stream",
                             json={"query": message.content, "history": history},
                             stream=True, timeout=30)

    answer = ""
    for line in response.iter_lines():
        if line and (s := line.decode()).startswith('data: '):
            chunk = json.loads(s[6:])
            token = chunk.get('token', '')
            if token:
                await msg.stream_token(token)
                answer += token
            elif chunk.get('complete'):
                processing_time = chunk.get('processing_time', 0)
                await msg.stream_token(f"\n处理耗时：{processing_time:.2f}秒")

    history.append({"role": "user", "content": message.content})
    history.append({"role": "assistant", "content": answer})
    cl.user_session.set("history", history)


if __name__ == '__main__':
    run_chainlit(target=__file__)