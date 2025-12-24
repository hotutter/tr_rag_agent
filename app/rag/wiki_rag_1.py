from app.database.wiki_es_save import Wiki
from app.llm.sync_llm import chat


def wiki_chat():
    history = []
    while True:
        query = input("请输入问题：")
        docs = Wiki.query(query)
        lists = list(range(0, len(docs), 2)) + list(range(len(docs) - 1, 0, -2))
        # print(lists)
        reference = " ".join([str(docs[i].source) + "\n" + docs[i].description for i in lists])
        prompt = f"请根据以下参考内容回答问题：\n{reference}\n问题：{query}\n答案："
        answer = chat(prompt, history)
        print("回答：", answer)
        history.append({"role": "user", "content": query})
        history.append({"role": "assistant", "content": answer})


if __name__ == '__main__':
    wiki_chat()
