def word_count(text):
    """Map each word (lowercased) to how many times it appears. Words are separated by any whitespace."""
    counts = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts
