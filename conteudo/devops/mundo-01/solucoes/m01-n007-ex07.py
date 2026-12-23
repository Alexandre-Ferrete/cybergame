def has_conflict(text):
    for line in text.splitlines():
        if line.startswith("<<<<<<<"):
            return True
    return False
