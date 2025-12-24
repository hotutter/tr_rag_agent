from app.database.wiki_es_save import Wiki
from app.llm.sync_llm import chat
from app.utils.embedding import get_embedding
from app.database.milvus_docs import VecIndex as DocVecIndex
from app.database.milvus_faq import VecIndex as FAQVecIndex
from app.utils.reranker import rank
from app.database.redis_save import QA
from model_metric.prompts_evaluation import *


def retrieve_docs(query):
    strategy = chat(STRATEGY_PROMPT.format(query=query), history, system_prompt="你是一个有用的助手。").strip()
    queries = {
        "假设问题检索": [chat(HYDE_PROMPT.format(query=query), history)],
        "子查询检索": [q.strip() for q in chat(SUBQUERY_PROMPT.format(query=query), history).split("\n") if q.strip()],
        "回溯问题检索": [chat(BACKTRACKING_PROMPT.format(query=query), history)]
    }.get(strategy, [query])
    print("原始问题：", query, "检索策略：", strategy, "查询：", queries, sep="\n" + "=" * 50 + "\n")

    all_docs = set()
    for _query in queries:
        _docs = set(list(DocVecIndex("children").search(get_embedding(_query))) + Wiki.query(_query))
        all_docs.update(_docs)

    for doc in all_docs:
        doc.score = rank(doc.parent, query)

    docs_ranked = sorted([doc for doc in all_docs if doc.score > 0.7], key=lambda x: x.score, reverse=True)
    return docs_ranked


def generate_answer(query, return_doc=False):
    if chat(SEARCH_JUDGE_PROMPT.format(query=query), history).lower() != "true":
        return chat(SMART_SPEAKER_PROMPT.format(query=query), history)

    docs_ranked = retrieve_docs(query)
    if not docs_ranked: return chat(SMART_SPEAKER_PROMPT.format(query=query), history)

    reference = "".join([f"{doc.source}\n{doc.parent}\n\n" for doc in docs_ranked[:5]])
    if return_doc:
        return answer, docs_ranked
    return chat(SMART_SPEAKER_WITH_REFERENCE_PROMPT.format(reference=reference, query=query), history)


if __name__ == "__main__":
    history = []
    while True:
        query = input("请输入问题：")
        results = QA.find(QA.query == query).all()
        if results:
            answer = results[0].answer
            print("缓存回答：", answer)
        else:
            query_vec = get_embedding(query)
            match_query = FAQVecIndex("faq").search(query_vec, topk=1)[0]
            if match_query.score > 0.82:
                print("FAQ回答：", match_query.answer)
                answer = match_query.answer
            else:
                answer = generate_answer(query)
                QA(query=query, answer=answer).save()
                print("回答：", answer)
        history.extend([{"role": "user", "content": query}, {"role": "assistant", "content": answer}])
