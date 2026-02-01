import hashlib
import itertools
import time
import multiprocessing as mp
from typing import Callable, Optional
from dataclasses import dataclass
from concurrent.futures import ProcessPoolExecutor, as_completed


@dataclass
class CrackResult:
    success: bool
    password: Optional[str] = None
    attempts: int = 0
    elapsed: float = 0.0
    speed: float = 0.0
    cancelled: bool = False


# Global variable for worker - avoids passing large data repeatedly
_worker_data = {}


def _init_worker(target_digest: bytes, algo: str, charset: str):
    """Initialize worker data once."""
    global _worker_data

    if algo == "md5":
        hash_fn = hashlib.md5
    elif algo == "sha1":
        hash_fn = hashlib.sha1
    elif algo == "sha256":
        hash_fn = hashlib.sha256
    else:
        hash_fn = hashlib.md5

    _worker_data = {
        'target': target_digest,
        'hash_fn': hash_fn,
        'charset': charset,
        'charset_len': len(charset),
    }


def _worker_task_fast(args):
    """Optimized worker that processes a range of combinations."""
    length, start_idx, end_idx = args

    target = _worker_data['target']
    hash_fn = _worker_data['hash_fn']
    charset = _worker_data['charset']
    charset_len = _worker_data['charset_len']

    count = 0

    # Pre-calculate to avoid repeated calls
    for i in range(start_idx, end_idx):
        # Fast conversion from index to password
        idx = i
        chars = []
        for _ in range(length):
            chars.append(charset[idx % charset_len])
            idx //= charset_len
        password = ''.join(reversed(chars))

        count += 1
        if hash_fn(password.encode()).digest() == target:
            return password, count

    return None, count


def brute_force_hash_parallel(
    target_hash: str,
    algo: str,
    charset: str,
    min_len: int,
    max_len: int,
    progress_callback: Optional[Callable] = None,
    num_workers: Optional[int] = None,
    should_stop: Optional[Callable] = None,
) -> CrackResult:
    """
    Parallel brute force attack using ProcessPoolExecutor.
    More robust for cancellation than Pool.
    """
    if num_workers is None:
        num_workers = mp.cpu_count()

    target_digest = bytes.fromhex(target_hash)
    start_time = time.time()
    total_attempts = 0

    # Larger chunk = less overhead
    chunk_size = 100_000

    pool = ProcessPoolExecutor(
        max_workers=num_workers,
        initializer=_init_worker,
        initargs=(target_digest, algo, charset)
    )

    try:
        for length in range(min_len, max_len + 1):
            if should_stop and should_stop():
                break

            total_combinations = len(charset) ** length
            futures = []

            # Send tasks in chunks
            for start_idx in range(0, total_combinations, chunk_size):
                if should_stop and should_stop():
                    break

                end_idx = min(start_idx + chunk_size, total_combinations)
                future = pool.submit(_worker_task_fast, (length, start_idx, end_idx))
                futures.append(future)

                # Process completed results to avoid accumulating too many futures
                if len(futures) >= num_workers * 4:
                    done_futures = []
                    for f in futures:
                        if f.done():
                            done_futures.append(f)

                    for f in done_futures:
                        futures.remove(f)
                        try:
                            password, count = f.result(timeout=0.1)
                            total_attempts += count
                            if password is not None:
                                pool.shutdown(wait=False, cancel_futures=True)
                                elapsed = time.time() - start_time
                                return CrackResult(
                                    success=True,
                                    password=password,
                                    attempts=total_attempts,
                                    elapsed=elapsed,
                                    speed=total_attempts / elapsed if elapsed > 0 else 0
                                )
                        except:
                            pass

                    # Report progress
                    if progress_callback:
                        elapsed = time.time() - start_time
                        speed = total_attempts / elapsed if elapsed > 0 else 0
                        progress_callback(total_attempts, speed)

            # Process remaining futures for this length
            for future in as_completed(futures):
                if should_stop and should_stop():
                    break

                try:
                    password, count = future.result(timeout=1)
                    total_attempts += count

                    if password is not None:
                        pool.shutdown(wait=False, cancel_futures=True)
                        elapsed = time.time() - start_time
                        return CrackResult(
                            success=True,
                            password=password,
                            attempts=total_attempts,
                            elapsed=elapsed,
                            speed=total_attempts / elapsed if elapsed > 0 else 0
                        )
                except:
                    pass

            # Progress at the end of each length
            if progress_callback:
                elapsed = time.time() - start_time
                speed = total_attempts / elapsed if elapsed > 0 else 0
                progress_callback(total_attempts, speed)

    finally:
        # Always close the pool
        pool.shutdown(wait=False, cancel_futures=True)

    elapsed = time.time() - start_time

    if should_stop and should_stop():
        return CrackResult(
            success=False,
            attempts=total_attempts,
            elapsed=elapsed,
            speed=total_attempts / elapsed if elapsed > 0 else 0,
            cancelled=True
        )

    return CrackResult(
        success=False,
        attempts=total_attempts,
        elapsed=elapsed,
        speed=total_attempts / elapsed if elapsed > 0 else 0
    )


def brute_force_hash(
    target_hash: str,
    algo: str,
    charset: str,
    min_len: int,
    max_len: int,
    progress_callback: Optional[Callable] = None,
    should_stop: Optional[Callable] = None,
) -> CrackResult:
    """
    Single-threaded brute force attack.
    More efficient for small search spaces.
    """
    if algo == "md5":
        hash_fn = hashlib.md5
    elif algo == "sha1":
        hash_fn = hashlib.sha1
    elif algo == "sha256":
        hash_fn = hashlib.sha256
    else:
        raise ValueError(f"Unsupported algorithm: {algo}")

    target_digest = bytes.fromhex(target_hash)
    attempts = 0
    start = time.time()
    last_callback = 0

    for length in range(min_len, max_len + 1):
        for combo in itertools.product(charset, repeat=length):
            if should_stop and should_stop():
                elapsed = time.time() - start
                return CrackResult(
                    success=False,
                    attempts=attempts,
                    elapsed=elapsed,
                    speed=attempts / elapsed if elapsed > 0 else 0,
                    cancelled=True
                )

            password = "".join(combo)
            attempts += 1

            # Callback every 10000 attempts
            if progress_callback and attempts - last_callback >= 10000:
                elapsed = time.time() - start
                speed = attempts / elapsed if elapsed > 0 else 0
                progress_callback(attempts, speed)
                last_callback = attempts

            if hash_fn(password.encode()).digest() == target_digest:
                elapsed = time.time() - start
                speed = attempts / elapsed if elapsed > 0 else 0

                if progress_callback:
                    progress_callback(attempts, speed)

                return CrackResult(
                    success=True,
                    password=password,
                    attempts=attempts,
                    elapsed=elapsed,
                    speed=speed,
                )

    elapsed = time.time() - start
    if progress_callback:
        progress_callback(attempts, attempts / elapsed if elapsed > 0 else 0)

    return CrackResult(
        success=False,
        attempts=attempts,
        elapsed=elapsed,
        speed=attempts / elapsed if elapsed > 0 else 0
    )
