"""
Hashcat engine for GPU-accelerated cracking.
"""

import subprocess
import tempfile
import os
import re
import time
import threading
from typing import Callable, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass
class HashcatResult:
    success: bool
    password: Optional[str] = None
    attempts: int = 0
    elapsed: float = 0.0
    speed: float = 0.0
    cancelled: bool = False


# Algorithm to hashcat mode mapping
HASH_MODES = {
    "md5": 0,
    "sha1": 100,
    "sha256": 1400,
}

# Charset to hashcat mask mapping
CHARSET_MASKS = {
    "digits": "?d",
    "lower": "?l",
    "upper": "?u",
    "alnum": "?h",  # ?h = ?l?d (lowercase + digits) - custom
    "all": "?a",
}


def is_hashcat_available() -> bool:
    """Check if hashcat is installed."""
    try:
        result = subprocess.run(
            ["hashcat", "--version"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except:
        return False


def get_hashcat_path() -> str:
    """Get hashcat path."""
    try:
        result = subprocess.run(
            ["which", "hashcat"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip() or "hashcat"
    except:
        return "hashcat"


def crack_with_hashcat(
    target_hash: str,
    algo: str,
    charset_name: str,
    min_len: int,
    max_len: int,
    progress_callback: Optional[Callable] = None,
    should_stop: Optional[Callable] = None,
) -> HashcatResult:
    """
    Run hashcat to crack the hash.

    Args:
        target_hash: Hash to crack
        algo: Algorithm (md5, sha1, sha256)
        charset_name: Charset name (digits, lower, upper, alnum, all)
        min_len: Minimum length
        max_len: Maximum length
        progress_callback: Callback(attempts, speed) to report progress
        should_stop: Function that returns True if we should stop
    """
    if algo not in HASH_MODES:
        return HashcatResult(success=False, cancelled=True)

    hash_mode = HASH_MODES[algo]

    # Build mask
    if charset_name == "alnum":
        # hashcat no tiene ?h built-in, usamos custom charset
        charset_flag = ["-1", "?l?d"]
        mask_char = "?1"
    else:
        charset_flag = []
        mask_char = CHARSET_MASKS.get(charset_name, "?a")

    # Create temporary files
    with tempfile.TemporaryDirectory() as tmpdir:
        hash_file = os.path.join(tmpdir, "hash.txt")
        pot_file = os.path.join(tmpdir, "hashcat.pot")

        # Write hash to file
        with open(hash_file, "w") as f:
            f.write(target_hash + "\n")

        # Build mask with length
        mask = mask_char * max_len

        # Hashcat command
        cmd = [
            get_hashcat_path(),
            "-m", str(hash_mode),
            "-a", "3",  # Brute force
            "--increment",
            "--increment-min", str(min_len),
            "--increment-max", str(max_len),
            "--potfile-path", pot_file,
            "--status",
            "--status-timer", "1",
            "--machine-readable",
            "-O",  # Optimized kernels
            "-w", "3",  # Workload high
            "--quiet",
            hash_file,
            mask,
        ]

        # Add custom charset if needed
        if charset_flag:
            cmd = cmd[:1] + charset_flag + cmd[1:]

        start_time = time.time()
        total_attempts = 0
        current_speed = 0
        found_password = None

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )

            # Read output in real time
            while True:
                if should_stop and should_stop():
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except:
                        process.kill()

                    elapsed = time.time() - start_time
                    return HashcatResult(
                        success=False,
                        attempts=total_attempts,
                        elapsed=elapsed,
                        speed=current_speed,
                        cancelled=True
                    )

                line = process.stdout.readline()
                if not line and process.poll() is not None:
                    break

                if line:
                    line = line.strip()

                    # Parse status line (machine-readable format)
                    # STATUS\t...\tSPEED\t...\tPROGRESS\t...
                    if line.startswith("STATUS"):
                        parts = line.split("\t")
                        for i, part in enumerate(parts):
                            if part == "SPEED" and i + 1 < len(parts):
                                try:
                                    # Speed in H/s
                                    current_speed = int(parts[i + 1])
                                except:
                                    pass
                            elif part == "PROGRESS" and i + 1 < len(parts):
                                try:
                                    total_attempts = int(parts[i + 1])
                                except:
                                    pass

                        if progress_callback:
                            progress_callback(total_attempts, current_speed)

                    # Look for cracked password
                    # Format: hash:password
                    elif ":" in line and target_hash.lower() in line.lower():
                        parts = line.split(":")
                        if len(parts) >= 2:
                            found_password = parts[-1]

            # Check if password was found in potfile
            if not found_password and os.path.exists(pot_file):
                with open(pot_file, "r") as f:
                    for line in f:
                        if target_hash.lower() in line.lower():
                            parts = line.strip().split(":")
                            if len(parts) >= 2:
                                found_password = parts[-1]
                                break

            elapsed = time.time() - start_time

            if found_password:
                return HashcatResult(
                    success=True,
                    password=found_password,
                    attempts=total_attempts,
                    elapsed=elapsed,
                    speed=current_speed
                )
            else:
                return HashcatResult(
                    success=False,
                    attempts=total_attempts,
                    elapsed=elapsed,
                    speed=current_speed
                )

        except Exception as e:
            elapsed = time.time() - start_time
            return HashcatResult(
                success=False,
                attempts=total_attempts,
                elapsed=elapsed,
                speed=current_speed,
                cancelled=True
            )


def benchmark_hashcat() -> dict:
    """
    Run a quick hashcat benchmark.
    Returns estimated speeds for each algorithm.
    """
    speeds = {}

    for algo, mode in HASH_MODES.items():
        try:
            result = subprocess.run(
                [get_hashcat_path(), "-m", str(mode), "-b", "--machine-readable"],
                capture_output=True,
                text=True,
                timeout=30
            )

            # Parse benchmark speed
            for line in result.stdout.split("\n"):
                if "SPEED" in line:
                    parts = line.split("\t")
                    for i, part in enumerate(parts):
                        if part == "SPEED" and i + 1 < len(parts):
                            try:
                                speeds[algo] = int(parts[i + 1])
                            except:
                                pass
                            break
        except:
            pass

    return speeds
