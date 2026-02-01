import string

# Conjuntos de caracteres soportados
CHARSETS = {
    "digits": string.digits,                          # 0123456789
    "lower": string.ascii_lowercase,                   # abcdefghijklmnopqrstuvwxyz
    "upper": string.ascii_uppercase,                   # ABCDEFGHIJKLMNOPQRSTUVWXYZ
    "alnum": string.ascii_lowercase + string.digits,   # a-z + 0-9
    "all": string.ascii_letters + string.digits + string.punctuation
}


def get_charset(name: str) -> str:
    """
    Devuelve el charset correspondiente al nombre indicado.

    :param name: nombre del charset (digits, lower, upper, alnum, all)
    :return: string con los caracteres permitidos
    :raises ValueError: si el charset no existe
    """
    if name not in CHARSETS:
        raise ValueError(
            f"Charset '{name}' no soportado. "
            f"Disponibles: {', '.join(CHARSETS.keys())}"
        )

    return CHARSETS[name]
