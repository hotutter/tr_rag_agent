import numpy as np
from pymilvus import MilvusClient, DataType

from conf import settings
from app.database.wiki_item import FAQ
from app.utils.embedding import get_embedding

dimension = 1024  # 向量维度
search_params = {"metric_type": "IP",
                 "params": {"nprobe": 10}}  # "metric_type": "IP"(相似度计算使用点积) "nprobe": 10 (只找相似度最近的10个聚类)
index_params = MilvusClient.prepare_index_params()
index_params.add_index(
    field_name="vec",  # 要创建索引的字段名
    index_type="IVF_FLAT",  # 索引类型: 倒排索引
    index_name="inverted_index",  # 字段名
    metric_type="IP",  # 相似度计算使用点积
    params={"nlist": 128},  # 聚类数量
)


# 单例模式: 控制全局只有一个示例, 适合数据库连接、缓存管理
class Singleton(type):
    _instances = {}

    def __call__(cls, name):
        k = name
        if k not in cls._instances:
            cls._instances[k] = super(Singleton, cls).__call__(name)
        return cls._instances[k]


class VecIndex(metaclass=Singleton):
    def __init__(self, collection_name):
        self.client = MilvusClient(
            uri=f'http://{settings.milvus_host}:{settings.milvus_port}',
            token=f"{settings.milvus_user}:{settings.milvus_password}"
        )
        schema = self.client.create_schema()
        schema.add_field(field_name="es_id", datatype=DataType.VARCHAR, max_length=100, is_primary=True)
        schema.add_field(field_name="vec", datatype=DataType.FLOAT_VECTOR, dim=dimension)
        schema.add_field(field_name="query", datatype=DataType.VARCHAR, max_length=100)
        schema.add_field(field_name="answer", datatype=DataType.VARCHAR, max_length=65535)
        schema.add_field(field_name="source", datatype=DataType.VARCHAR, max_length=100)

        self.collection_name = collection_name
        if not self.client.has_collection(self.collection_name):
            self.client.create_collection(collection_name=self.collection_name,
                                          schema=schema,
                                          index_params=index_params)

    def insert(self, embeddings, querys, answers, ids, source):
        data = []
        for i, doc in enumerate(querys):
            data.append({
                "es_id": ids[i],
                "query": doc,
                "vec": embeddings[i],
                "answer": answers[i],
                "source": source[i]
            })
        if data:
            self.client.upsert(collection_name=self.collection_name, data=data)

    def search(self, vec, topk=3):
        vec = np.expand_dims(vec, axis=0)
        hits = self.client.search(collection_name=self.collection_name,
                                  data=vec.tolist(),
                                  anns_field="vec",
                                  limit=topk,
                                  search_params=search_params,
                                  output_fields=["es_id", "query", 'answer', "source"])[0]
        # print(hits)
        return [FAQ(id=hit.entity.get("es_id"), query=hit.entity.get("query"), answer=hit.entity.get("answer"),
                    source=hit.entity.get("source"), score=hit.distance) for hit in hits]

    def load(self, items):
        for item in items:
            embed = get_embedding(item.query)
            # print(item)
            VecIndex("wiki_qa").insert([embed.tolist()], [item.query], [item.answer], [item.id], [item.source])
            # print(item.meta.id, item.title, item.parent, item.source)


if __name__ == '__main__':
    # vec = get_embedding("猴子")
    # hits = VecIndex("teach_book").search(vec)
    # for hit in hits:
    #     print(hit.parent)
    # # print(f"ID: {hit.entity.get('es_id')}, Distance: {hit.distance}, body: {hit.entity.get('body')}")
    # vec2 = get_embedding("这是一个测试2")
    # VecIndex("teach_book").insert([vec, vec2], ["测试1", "测试2"], ["测试这个测试1", "测试这个测试2"], ['1', '2'], ["测试1", "测试2"])

    items = [FAQ(id='0', query='弱效治疗药水能回复多少生命值？', answer='使用弱效治疗药水可立即回复50点生命值。',
                 source='义务教育教科书·语文一年级上册', score=0.0), FAQ(id='1', query='弱效治疗药水有哪些获取方式？',
                                                                         answer='弱效治疗药水可通过以下方式获取：向商人或骷髅商人购买；在肉山前阶段的罐子或地图生成的宝箱中随机发现；击败肉山前的部分Boss有概率掉落；也可通过合成制作。',
                                                                         source='义务教育教科书·语文一年级上册',
                                                                         score=0.0)]
    # items = [FAQ(id='', query='拼音字母朋友是什么呀？', answer='拼音字母朋友就是像小精灵一样的字母，它们会发出不同的声音，帮助我们认识汉字和说话哦！', source='义务教育教科书·语文一年级上册', score=0.0), FAQ(id='', query='今天我们要认识几个拼音小精灵呀？', answer='六个拼音小精灵！', source='义务教育教科书·语文一年级上册', score=0.0)]
    VecIndex("wiki_qa").load(items)
