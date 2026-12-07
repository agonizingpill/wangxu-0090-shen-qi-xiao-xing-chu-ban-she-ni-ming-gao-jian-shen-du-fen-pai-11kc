"""Use only anonymous synopsis evidence in the topical worker."""
from core.errors import DomainError
from domain.topic_model import screen


def run(conn,kind,payload):
    if kind=="blind_topic":
        return screen(conn,payload["code"])
    raise DomainError(422,"Unknown editorial fit task")
