from app.database.wiki_es_save import Wiki
from app.llm.sync_llm import chat
from app.database.redis_save import QA
from app.utils.embedding import get_embedding
from app.database.milvus_docs import VecIndex as DocVecIndex
from app.database.milvus_faq import VecIndex as FAQVecIndex
from app.utils.reranker import rank

history = []
while True:
    query = input("请输入问题：")
    qa = QA.find(QA.query == query).all()
    if qa:
        answer = qa[0].answer
        print("cache回答：", answer)
    else:
        query_vec = get_embedding(query)
        match_query = FAQVecIndex("wiki_qa").search(query_vec, topk=1)[0]
        if match_query.score > 0.83:
            answer = match_query.answer
            print("FAQ回答：", answer)
        else:
            prompt = f"请判断用户的问题是否需要搜索知识库，知识库中包含泰拉瑞亚的游戏wiki，如果用户问题需要这些知识，请返回true，否则返回false。不要回复其他内容。这是用户的问题：{query}"
            answer = chat(prompt)
            if answer.lower() == "true":
                query_vec = get_embedding(query)
                docs_1 = DocVecIndex("wiki_item").search(query_vec)
                docs_2 = Wiki.query(query)
                docs = set(docs_1 + docs_2)
                docs_ranked = sorted(docs, key=lambda x: rank(x.description, query), reverse=True)
                step = 1 if len(docs) % 2 == 0 else 2
                lists = list(range(0, len(docs), 2)) + list(range(len(docs) - step, 0, -2))
                reference = " ".join([str(docs_ranked[i].source) + "\n" + docs_ranked[i].description for i in lists])
                prompt = f"请根据以下参考内容回答问题：\n{reference}\n问题：{query}\n答案："
            else:
                prompt = query
            answer = chat(prompt, history)
            print("回答：", answer)
            QA(query=query, answer=answer).save()
    history.append({"role": "user", "content": query})
    history.append({"role": "assistant", "content": answer})
