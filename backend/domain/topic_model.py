"""Infer editorial topic from anonymous synopsis alone using sparse TF-IDF."""
from collections import Counter
from hashlib import sha256
import json

from psycopg.types.json import Jsonb
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

from core.errors import DomainError
from domain import catalog


def screen(conn,code):
    paper=catalog.manuscript(conn,code)
    rows=conn.execute("SELECT * FROM topic_references ORDER BY code").fetchall()
    labels=[r["topic"] for r in rows]
    counts=Counter(labels)
    if len(counts)<2 or min(counts.values())<7:
        raise DomainError(409,"Need seven anonymous examples per editorial topic")
    model=make_pipeline(TfidfVectorizer(analyzer="char",ngram_range=(2,3),sublinear_tf=True),MultinomialNB(alpha=.08))
    model.fit([r["synopsis"] for r in rows],labels)
    vector=model[0].transform([paper["abstract"]])
    if not vector.nnz:
        raise DomainError(409,"Abstract has no supported topic terms")
    probabilities=model[-1].predict_proba(vector)[0]
    picks=[{"topic":str(label),"probability":round(float(value),6)}
           for label,value in zip(model.classes_,probabilities,strict=True)]
    picks.sort(key=lambda r:(-r["probability"],r["topic"]))
    digest=sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    result={"ranked":picks,"sample_count":len(rows),"character_ngrams":int(vector.nnz)}
    return conn.execute("INSERT INTO screenings(manuscript,recommendations,corpus_sha256) VALUES(%s,%s,%s) RETURNING *",
                        (code,Jsonb(result),digest)).fetchone()


def get(conn,ident):
    row=conn.execute("SELECT * FROM screenings WHERE id=%s",(ident,)).fetchone()
    if row is None:
        raise DomainError(404,"Anonymous topic screen not found")
    return row
