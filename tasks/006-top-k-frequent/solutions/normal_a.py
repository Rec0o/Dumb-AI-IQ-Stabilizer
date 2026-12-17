def top_k_frequent(items, k):
    return list(dict.fromkeys(items))[:k]
