# 泰拉瑞亚Wiki RAG问答系统
一个基于检索增强生成（RAG）技术的泰拉瑞亚游戏Wiki智能问答系统。该系统能够从泰拉瑞亚Wiki抓取游戏知识，构建向量数据库，并提供精准的自然语言问答功能。


## 功能特性
- 智能检索: 基于向量和关键词相似度的精准文档检索

- AI问答: 使用大语言模型生成准确、可靠的游戏攻略答案

- 知识全面: 覆盖物品合成、BOSS打法、NPC信息等全方面游戏内容


## 项目结构

```
game_rag_agent/
├── agent/              # agent
├── crawler/            # 科学数据迁移
├── processor/          # 数据处理
├── database/           # 数据库管理
├── llm/                # 大模型生成
├── rag/                # rag
├── remote/             # 需要在远程运行的代码
├── utils/              # 向量、排序工具
├── .env                # 配置文件
├── conf                # 配置文件
├── poetry.lock         # 配置文件
└── pyproject.toml      # 配置文件
```

## 快速开始
### 环境要求
- Python >=3.10,<4.0
- poetry==1.5.0

### 安装步骤
- 克隆项目

```shell
git clone http://8.138.38.250/nb_5r/game_rag_agent.git
```

- 安装依赖

```shell
poetry install
```

- 环境配置
```
编辑.env文件，设置API密钥和配置
```

### 基础使用
```shell
docker run -p 8099:8099 -v "D:/Resilio-Sync/game_rag_agent/.env:/code/.env" app
# 1. 启动问答系统
python rag/wiki_rag_3.py 
```



让泰拉瑞亚的游戏体验更加智能和便捷！ 