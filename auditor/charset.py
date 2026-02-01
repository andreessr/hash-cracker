import string

# Supported character sets
CHARSETS = {
    "digits": string.digits,                          # 0123456789
    "lower": string.ascii_lowercase,                   # abcdefghijklmnopqrstuvwxyz
    "upper": string.ascii_uppercase,                   # ABCDEFGHIJKLMNOPQRSTUVWXYZ
    "alnum": string.ascii_lowercase + string.digits,   # a-z + 0-9
    "all": string.ascii_letters + string.digits + string.punctuation
}


def get_charset(name: str) -> str:
    """
    Returns the charset corresponding to the given name.

    :param name: charset name (digits, lower, upper, alnum, all)
    :return: string with allowed characters
    :raises ValueError: if charset does not exist
    """
    if name not in CHARSETS:
        raise ValueError(
            f"Charset '{name}' not supported. "
            f"Available: {', '.join(CHARSETS.keys())}"
        )

    return CHARSETS[name]
