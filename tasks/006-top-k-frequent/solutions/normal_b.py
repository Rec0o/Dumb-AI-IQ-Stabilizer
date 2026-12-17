from collections import Counter


def top_k_frequent(items, k):
    counts = Counter(items)
    first_seen = {}
    for index, item in enumerate(items):
        first_seen.setdefault(item, index)
    ranked = sorted(counts, key=lambda item: (-counts[item], first_seen[item]))
    return ranked[:k]
