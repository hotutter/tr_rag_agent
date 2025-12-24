from app.database.wiki_clean_database_save import ItemClean
from app.llm.sync_llm import chat
from app.database.wiki_database_save import Item


def description_llm(description):
    prompt = f"这是一篇游戏的物品介绍，请帮我润色成一篇表述清晰的文章，不超过512字，不要解释，不要写注释提示"
    description = chat(description, system_prompt=prompt)

    return description


def description_clean(description):
    lines = description.strip().split('\n')
    cleaned_lines = []

    for line in lines:
        line = line.strip()

        if not line:
            continue

        if line.startswith('//') or line.startswith('<'):
            continue

        if any(keyword in line for keyword in [
            'Tips：本文最近1个月没有更新'
            '已复制, 快去粘贴吧~',
            '下载app分享☆收藏',
            '本文参考∶',
            '(๑•̀ㅂ•́)و✧'
        ]):
            continue

        cleaned_lines.append(line)

    return '\n'.join(cleaned_lines)


if __name__ == '__main__':
    results = Item().query_all()
    for result in results:
        name = result.name
        description = result.description
        description = description_clean(description)
        description = description_llm(description)

        ItemClean(name=name, description=description).insert()
