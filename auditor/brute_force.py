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
    Brute force ZIP password.

    :param zip_path: Path to the ZIP file
    :param charset: Charset to use
    :param min_len: Minimum length
    :param max_len: Maximum length
    :param progress_callback: Optional function that receives attempts (int)
    :return: Dictionary with the result
    """
    if min_len <= 0 or max_len < min_len:
        raise ValueError("Invalid password lengths")

    attempts = 0
    start_time = time.time()

    try:
        zip_file = zipfile.ZipFile(zip_path)
        test_file = zip_file.namelist()[0]
    except zipfile.BadZipFile:
        raise ValueError("The provided file is not a valid ZIP")
    except IndexError:
        raise ValueError("The ZIP contains no files")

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