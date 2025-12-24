import json, uuid, time

from fastapi import FastAPI, WebSocket
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger

from app.database.wiki_es_save import Wiki
from app.llm.async_llm import chat as async_chat
from app.llm.sync_llm import chat as sync_chat
from app.utils.embedding import get_embedding
from app.database.milvus_docs import VecIndex as DocVecIndex
from app.database.milvus_faq import VecIndex as FAQVecIndex
from app.utils.reranker import rank
from app.database.redis_save import QA

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

logger.add("../log/wiki_rag.log", rotation="1 MB", level="INFO")

class QueryRequest(BaseModel):
    query: str
    history: list = []


async def stream_answer(answer, session_id, query_type, start_time):
    for char in answer:
        yield {"token": char, "session_id": session_id, "query_type": query_type}
    yield {"token": "", "complete": True, "processing_time": time.time() - start_time}


async def stream_llm(prompt, history, session_id, query_type, start_time, query):
    chunks = []
    system_prompt = "你是一个泰拉瑞亚智能机器人，主打分享泰拉瑞亚知识的功能，不要多余解释，只说你的回答"
    stream = await async_chat(prompt, history, system_prompt=system_prompt)

    async for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            token = chunk.choices[0].delta.content
            chunks.append(token)
            yield {"token": token, "session_id": session_id, "query_type": query_type}

    QA(query=query, answer=''.join(chunks)).save()
    yield {"token": "", "complete": True, "processing_time": time.time() - start_time}


async def stream_response(query, history, session_id):
    start = time.time()


    cached = QA.find(QA.query == query).all()

    if cached:
        # 将缓存的回答封装成流式回复
        logger.info(f"使用缓存的答案： {cached[0].answer}")
        async for chunk in stream_answer(cached[0].answer, session_id, "cache", start):
            yield chunk
        return


    faq_results = FAQVecIndex("wiki_qa").search(get_embedding(query), topk=1)
    if faq_results and faq_results[0].score > 0.82:
        # 将FAQ的回答封装成流式回复
        logger.info(f"使用faq的答案： {faq_results[0].answer}")
        async for chunk in stream_answer(faq_results[0].answer, session_id, "faq", start):
            yield chunk
        return

    # 判断是否需要搜索知识库
    _prompt = f"请判断用户的问题是否需要搜索知识库，知识库中包含泰拉瑞亚的wiki，如果用户问题需要这些知识，请返回true，否则返回false。不要回复其他内容。这是用户的问题：{query}"
    # 这里调用大模型返回的是True or False，所以这里用sync_chat
    if_need_search = sync_chat(_prompt, history)
    logger.info(f"是否需要搜索知识库： {if_need_search}")
    if if_need_search not in ["true", "false"]:
        logger.warning(f"Invalid answer: {if_need_search}")
    if if_need_search.lower() == "true":
        docs1 = DocVecIndex("description").search(get_embedding(query))
        docs2 = Wiki.query(query)
        docs = set(docs1 + docs2)

        for doc in docs:
            doc.score = rank(doc.description, query)
        filtered = [doc for doc in docs if doc.score > 0.7]
        ranked = sorted(filtered, key=lambda x: x.score, reverse=True)
        logger.info(f"搜索结果： {ranked}")

        chunks = []
        if ranked:
            reference = "\n".join(f"{doc.source}\n{doc.description}" for doc in ranked)
            prompt = f"请根据以下参考内容回答问题：\n{reference}\n问题：{query}\n答案："
            async for chunk in stream_llm(prompt, history, session_id, "rag", start, query):
                chunks.append(chunk.get("token", ""))
                yield chunk
            logger.info(f"RAG回答： {''.join(chunks)}")
        else:
            async for chunk in stream_llm(query, history, session_id, "llm", start, query):
                chunks.append(chunk.get("token", ""))
                yield chunk
            logger.info(f"大模型回答： {''.join(chunks)}")
    else:
        chunks = []
        async for chunk in stream_llm(query, history, session_id, "llm", start, query):
            chunks.append(chunk.get("token", ""))
            yield chunk
        logger.info(f"大模型回答： {''.join(chunks)}")

@app.post("/api/query/stream")  #HTTP SSE
async def query_stream(request: QueryRequest):
    sid = str(uuid.uuid4())
    return StreamingResponse((f"data: {json.dumps(chunk)}\n\n" async for chunk in stream_response(request.query, request.history, sid)),
                             media_type="text/event-stream", headers={"Cache-Control": "no-cache", "Connection": "keep-alive"})


@app.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        request_data = json.loads(data)
        query = request_data.get("query", "").strip()
        if not query:
            await websocket.send_json({"type": "error", "error": "Empty query"})
            continue

        sid = str(uuid.uuid4())
        await websocket.send_json({"type": "start", "session_id": sid})

        async for chunk in stream_response(query, request_data.get("history", []), sid):
            if chunk.get("complete"):
                await websocket.send_json({"type": "end", "complete": True, "processing_time": chunk.get("processing_time", 0)})
            else:
                await websocket.send_json({"type": "token", "token": chunk.get("token", ""), "session_id": chunk.get("session_id", ""), "query_type": chunk.get("query_type", "unknown")})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8099)
