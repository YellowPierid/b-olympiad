from openai import OpenAI
from models import db, PastPaper

client = OpenAI()

def _build_embed_text(paper):
    tags = ", ".join(paper.topic_tags) if paper.topic_tags else ""
    return f"{paper.translated_english_text} [MODE: {paper.task_mode}] [TAGS: {tags}]"

def embed_paper(paper):
    text = _build_embed_text(paper)
    response = client.embeddings.create(input=text, model="text-embedding-3-small")
    paper.embedding_vector = response.data[0].embedding
    db.session.commit()

def embed_all_unembedded():
    """Embed all papers with NULL embedding_vector. Returns count processed."""
    papers = PastPaper.query.filter(PastPaper.embedding_vector == None).all()
    for paper in papers:
        embed_paper(paper)
    return len(papers)

def find_similar_papers(query_text, top_k=3):
    """Return top_k PastPaper objects most similar to query_text."""
    response = client.embeddings.create(input=query_text, model="text-embedding-3-small")
    query_vector = response.data[0].embedding
    results = (
        PastPaper.query
        .filter(PastPaper.embedding_vector != None)
        .order_by(PastPaper.embedding_vector.cosine_distance(query_vector))
        .limit(top_k)
        .all()
    )
    return results
