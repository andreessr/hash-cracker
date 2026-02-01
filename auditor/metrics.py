def search_space_size(charset_len: int, min_len: int, max_len: int) -> int:
    """
    Calcula el tamaño total del espacio de búsqueda.

    Ejemplo:
    charset_len = 10 (digits)
    min_len = 1
    max_len = 3
    => 10^1 + 10^2 + 10^3
    """
    if min_len <= 0 or max_len < min_len:
        raise ValueError("Valores de longitud inválidos")

    total = 0
    for length in range(min_len, max_len + 1):
        total += charset_len ** length

    return total


def attempts_per_second(attempts: int, elapsed: float) -> float:
    """
    Calcula la velocidad del ataque (intentos por segundo)
    """
    if elapsed <= 0:
        return 0.0

    return attempts / elapsed
