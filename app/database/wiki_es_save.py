from elasticsearch_dsl import Document, Text, connections, Keyword

from conf import settings
from app.database.wiki_item import WikiItem
from app.database.wiki_clean_database_save import ItemClean

# Define a default Elasticsearch client
connections.create_connection(hosts=settings.es_host,
                              verify_certs=False,
                              ssl_assert_hostname=False,
                              http_auth=(settings.es_user, settings.es_password))


class Wiki(Document):
    name = Text(analyzer='smartcn')
    description = Text(analyzer='smartcn')
    source = Keyword()

    class Index:
        name = 'wiki'
        settings = {
            "number_of_shards": 2,
        }

    def save(self, **kwargs):
        self.lines = len(self.description.split())
        return super().save(**kwargs)

    @classmethod
    def query(cls, text):
        items = cls.search().query("match", description=text)[:10].execute()
        return [WikiItem(id=item.meta.id, name=item.name, description=item.description, source=item.source) for item in
                items]

    @classmethod
    def scan(self):
        s = self.search()
        for item in s.scan():
            yield item


def wiki_init():
    Wiki.init()
    items = ItemClean.query_all()
    for i, item in enumerate(items):
        name = item.name
        description = item.description
        wiki = Wiki(name=name, description=description, source=item.id)
        wiki.save()


if __name__ == '__main__':
    wiki = Wiki()
    wiki_init()

    # print(Wiki.query("治疗药水"))
