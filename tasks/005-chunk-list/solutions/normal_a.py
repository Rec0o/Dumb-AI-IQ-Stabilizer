def chunk_list(items, size):
    return [items[index:index + size] for index in range(size, len(items), size)]
