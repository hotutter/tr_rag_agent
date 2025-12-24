from sqlmodel import Field, Session, SQLModel, create_engine, select
from sqlalchemy.dialects.mysql import LONGTEXT

from conf import settings

engine = create_engine(settings.url)


class Item(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    description: str = Field(sa_type=LONGTEXT)

    def insert(self):
        with Session(engine) as session:
            session.add(self)
            session.commit()

        return self

    @classmethod
    def query(cls, name):
        with Session(engine) as session:
            statement = select(cls).where(cls.name == name)
            res = session.exec(statement).first()

        return res

    @classmethod
    def query_all(cls):
        with Session(engine) as session:
            statement = select(cls)
            res = session.exec(statement).all()

        return res


if __name__ == '__main__':
    SQLModel.metadata.create_all(engine)

    item = Item().query(name="变态人")
    print(item)
