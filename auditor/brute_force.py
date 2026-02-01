import zipfile
import itertools
import time


def brute_force_zip(
    zip_path: str,
    charset: str,
    min_len: int,
    max_len: int,
    progress_callback=None
) -> dict:
    """
    Fuerza bruta de contraseña ZIP.

    :param zip_path: Ruta al archivo ZIP
    :param charset: Charset a utilizar
    :param min_len: Longitud mínima
    :param max_len: Longitud máxima
    :param progress_callback: Función opcional que recibe attempts (int)
    :return: Diccionario con el resultado
    """
    if min_len <= 0 or max_len < min_len:
        raise ValueError("Longitudes de contraseña inválidas")

    attempts = 0
    start_time = time.time()

    try:
        zip_file = zipfile.ZipFile(zip_path)
        test_file = zip_file.namelist()[0]
    except zipfile.BadZipFile:
        raise ValueError("El archivo proporcionado no es un ZIP válido")
    except IndexError:
        raise ValueError("El ZIP no contiene archivos")

    for length in range(min_len, max_len + 1):
        for combination in itertools.product(charset, repeat=length):
            password = "".join(combination)
            attempts += 1

            if progress_callback:
                progress_callback(attempts)

            try:
                zip_file.open(test_file, pwd=password.encode()).read(1)
                elapsed = time.time() - start_time
                return {
                    "success": True,
                    "password": password,
                    "attempts": attempts,
                    "time": elapsed
                }
            except Exception:
                pass

    elapsed = time.time() - start_time
    return {
        "success": False,
        "password": None,
        "attempts": attempts,
        "time": elapsed
    }