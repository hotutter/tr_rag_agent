import json

import simple_pickle as sp
from pydantic import BaseModel
from tqdm import tqdm

from app.database.wiki_es_save import Wiki
from app.llm.sync_llm import chat
from model_metric.prompts_gen_data import *


class Item(BaseModel):
    question: str
    answer: str
    ground_truth: str
    contexts: str


def crite_qa(question, answer, context):
    groundedness_score = chat(question_groundedness_critique_prompt.format(context=context, question=question))
    not_standalone_score = chat(question_standalone_critique_prompt.format(question=question))
    # answer_score = chat(evaluation_prompt.format(question=question, answer=answer, ground_truth=context))
    print(context, groundedness_score, not_standalone_score)
    return groundedness_score, not_standalone_score


def gen_and_crite_qa(context):
    qa = chat(qa_generation_prompt.format(context=context))
    qa = json.loads(qa)
    q, a = qa["事实型问题"], qa["答案"]
    groundedness_score, not_standalone_score = crite_qa(question=q.strip("事实型问题："), answer=a.strip("答案："), context=context)
    print(context)
    print("-" * 50)
    print(q, a, sep="\n")
    print("-" * 50)
    print(groundedness_score, not_standalone_score)
    groundedness_score, not_standalone_score = json.loads(groundedness_score), json.loads(not_standalone_score)
    if all([int(groundedness_score["总评分"]) >= 5, int(not_standalone_score["总评分"]) >= 5]):
        return Item(question=q.strip("事实型问题："), answer="", contexts=context, ground_truth=a.strip("答案："))


def rag(query, context):
    prompt = f"请根据以下参考内容回答问题：\n{context}\n问题：{query}\n答案："
    answer = chat(prompt, system_prompt="你是一个泰拉瑞亚助手，主打智能搜索wiki的功能，不要额外解释，只说你的回答")
    return answer


if __name__ == '__main__':
    contexts = [item.description for item in Wiki.scan()]
    results = []
    for context in tqdm(contexts):
        for _ in range(3):
            item = gen_and_crite_qa(context)
            if item:
                results.append(item)
                break

    sp.write_pickle(results, 'data.pkl')

    results = sp.read_pickle('data.pkl')
    with open('data.jsonl', 'w', encoding='utf-8') as f:
        for item in results:
            item.answer = rag(item.question, item.contexts)
            print(item.model_dump())
            json.dump(item.model_dump(), f, ensure_ascii=False)
            f.write('\n')

