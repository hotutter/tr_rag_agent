from conf import settings
from redis_om import HashModel, get_redis_connection, Field, Migrator

redis = get_redis_connection(
    host=settings.redis_host,
    port=settings.redis_port,
    password=settings.redis_password,
    decode_responses=True
)


class QA(HashModel):
    query: str = Field(index=True)
    answer: str

    class Meta:
        database = redis


Migrator().run()


def insert_qa():
    andrew = QA(query="Andrew", answer="adafa")
    # print(andrew.pk)
    andrew.save()
    # andrew.expire(120) # 失效时间


def find_qa():
    results = QA.find(QA.query == "Andrew").all()

    return results


if __name__ == '__main__':
    insert_qa()
    find_qa()
