import numpy as np
from pymilvus import MilvusClient, DataType

from conf import settings
from app.database.wiki_item import WikiItem
from app.database.wiki_es_save import Wiki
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
        schema.add_field(field_name="name", datatype=DataType.VARCHAR, max_length=100)
        schema.add_field(field_name="description", datatype=DataType.VARCHAR, max_length=65535)
        schema.add_field(field_name="source", datatype=DataType.VARCHAR, max_length=100)

        self.collection_name = collection_name
        if not self.client.has_collection(self.collection_name):
            self.client.create_collection(collection_name=self.collection_name,
                                          schema=schema,
                                          index_params=index_params)

    def insert(self, embeddings, name, description, ids, source):
        data = []
        for i, doc in enumerate(description):
            data.append({
                "es_id": ids[i],
                "name": name[i],
                "description": doc,
                "vec": embeddings[i],
                "source": source[i]
            })

        if data:
            self.client.upsert(collection_name=self.collection_name, data=data)

    def search(self, vec, topk=3):
        vec = np.expand_dims(vec, axis=0)
        # print(vec)
        hits = self.client.search(collection_name=self.collection_name,
                                  data=vec.tolist(),
                                  anns_field="vec",
                                  limit=topk,
                                  search_params=search_params,
                                  output_fields=["es_id", "description", "source"])[0]
        # print(hits)
        return [
            WikiItem(id=hit.entity.get("es_id"), name=hit.entity.get("name"), description=hit.entity.get("description"),
                     source=hit.entity.get("source"), score=hit.distance) for hit in hits]

    def load(self):
        for item in Wiki.scan():
            embed = get_embedding(item.description)
            VecIndex("wiki_item").insert([embed.tolist()], [item.name], [item.description], [item.meta.id],
                                         [str(item.source)])
            # print(item.meta.id, item.title, item.body, item.source)


if __name__ == '__main__':
    # VecIndex("wiki_item").load()

    res = VecIndex("wiki_item").search(get_embedding("战士的毕业装备是啥"))
    print(res)
