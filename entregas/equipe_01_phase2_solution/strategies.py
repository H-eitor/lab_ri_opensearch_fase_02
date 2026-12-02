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


def rerank_candidates(query, candidates, documents, scorer, limit):
    """Reordena apenas os candidatos existentes com um cross-encoder."""
    # candidatos únicos, preservando ordem, e que existam em `documents`
    ids, seen = [], set()
    for doc_id, _ in candidates:
        if doc_id in seen or doc_id not in documents:
            continue
        seen.add(doc_id)
        ids.append(doc_id)
    if not ids:
        return []

    pairs = [(query, documents[d]["text"]) for d in ids]
    raw = scorer.predict(pairs)
    scores_list = [float(s) for s in list(raw)]

    if len(scores_list) != len(ids):
        raise ValueError(
            f"scorer retornou {len(scores_list)} scores para {len(ids)} pares"
        )
    if not all(math.isfinite(s) for s in scores_list):
        raise ValueError("scorer retornou score não finito")

    return _sorted_top(dict(zip(ids, scores_list)), limit)