def parse_duration(text):
    if text and text[-1] in "hms":
        return int(text[:-1])
    raise ValueError(text)
