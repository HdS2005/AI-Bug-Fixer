def title_case(sentence):
    """Capitalise the first letter of every word and lowercase the rest. Words are joined by one space."""
    return " ".join(word.capitalize() for word in sentence.split())
