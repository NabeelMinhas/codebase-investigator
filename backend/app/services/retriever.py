from __future__ import annotations

import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_/-]*")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def lexical_score(query_tokens: list[str], chunk: dict) -> float:
    haystack = f"{chunk['file_path']} {chunk['content']}".lower()
    score = 0.0
    for token in query_tokens:
        if token in haystack:
            score += 2.0
    return score


def tfidf_scores(query: str, chunks: list[dict]) -> list[float]:
    query_tokens = tokenize(query)
    if not query_tokens:
        return [0.0 for _ in chunks]

    document_tokens = [tokenize(f"{chunk['file_path']} {chunk['content']}") for chunk in chunks]
    df = Counter()
    for tokens in document_tokens:
        for token in set(tokens):
            df[token] += 1

    total_docs = max(len(chunks), 1)
    query_counts = Counter(query_tokens)
    query_vector = {}
    for token, count in query_counts.items():
        idf = math.log((1 + total_docs) / (1 + df[token])) + 1
        query_vector[token] = count * idf

    query_norm = math.sqrt(sum(value * value for value in query_vector.values())) or 1.0

    scores: list[float] = []
    for tokens in document_tokens:
        counts = Counter(tokens)
        doc_vector = {}
        for token, count in counts.items():
            idf = math.log((1 + total_docs) / (1 + df[token])) + 1
            doc_vector[token] = count * idf
        doc_norm = math.sqrt(sum(value * value for value in doc_vector.values())) or 1.0
        dot = sum(query_vector.get(token, 0.0) * doc_vector.get(token, 0.0) for token in query_vector)
        scores.append(dot / (query_norm * doc_norm))
    return scores


def hybrid_retrieve(question: str, chunks: list[dict], top_k: int) -> list[dict]:
    query_tokens = tokenize(question)
    tfidf = tfidf_scores(question, chunks)
    ranked: list[tuple[float, dict]] = []
    for index, chunk in enumerate(chunks):
        lexical = lexical_score(query_tokens, chunk)
        score = lexical + (tfidf[index] * 8.0)
        ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [{**chunk, "retrieval_score": score} for score, chunk in ranked[:top_k] if score > 0]

