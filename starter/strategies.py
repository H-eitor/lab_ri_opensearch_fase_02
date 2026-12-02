import math


def _validate_ranking(ranking, name):
    for item in ranking:
        doc_id, score = item
        if not isinstance(doc_id, str):
            raise TypeError(f"{name}: doc_id deve ser str, recebido {type(doc_id)}")
        if not math.isfinite(score):
            raise ValueError(f"{name}: score não finito para {doc_id}")


def _sorted_top(scores, limit):
    # score decrescente, doc_id crescente no empate
    ordered = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    return [(d, float(s)) for d, s in ordered[:max(0, limit)]]


def fuse_rankings(lexical, dense, k, limit):
    """RRF: score(d) = soma 1/(k + posição), posição começando em 1."""
    if k <= 0:
        raise ValueError("k deve ser positivo")
    _validate_ranking(lexical, "lexical")
    _validate_ranking(dense, "dense")

    scores = {}
    for ranking in (lexical, dense):
        seen = set()
        pos = 0
        for doc_id, _ in ranking:
            if doc_id in seen:      # ignora duplicatas, mantendo a melhor posição
                continue
            seen.add(doc_id)
            pos += 1
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + pos)
    return _sorted_top(scores, limit)


RERANK_POOL = 30      # quantos candidatos o cross-encoder reordena
USE_TITLE = True     # True para usar título + texto (alteração anterior)


def rerank_candidates(query, candidates, documents, scorer, limit):
    """Reordena só os RERANK_POOL primeiros candidatos com o cross-encoder.

    Os demais candidatos ficam depois deles, na ordem em que chegaram,
    com scores abaixo do menor score do pool reranqueado.
    """
    if RERANK_POOL <= 0:
        raise ValueError("RERANK_POOL deve ser positivo")

    # candidatos únicos, preservando ordem, e que existam em `documents`
    ids, seen = [], set()
    for doc_id, _ in candidates:
        if doc_id in seen or doc_id not in documents:
            continue
        seen.add(doc_id)
        ids.append(doc_id)
    if not ids:
        return []

    head, tail = ids[:RERANK_POOL], ids[RERANK_POOL:]

    def doc_text(d):
        doc = documents[d]
        return f'{doc["title"]}. {doc["text"]}' if USE_TITLE else doc["text"]

    pairs = [(query, doc_text(d)) for d in head]
    raw = scorer.predict(pairs)
    scores_list = [float(s) for s in list(raw)]

    if len(scores_list) != len(head):
        raise ValueError(
            f"scorer retornou {len(scores_list)} scores para {len(head)} pares"
        )
    if not all(math.isfinite(s) for s in scores_list):
        raise ValueError("scorer retornou score não finito")

    reranked = _sorted_top(dict(zip(head, scores_list)), len(head))

    # cauda: mantém a ordem original, sempre abaixo do pior score reranqueado
    floor = min(scores_list)
    tail_scored = [(d, floor - 1.0 - i * 1e-3) for i, d in enumerate(tail)]

    return (reranked + tail_scored)[:max(0, limit)]