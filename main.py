#!/usr/bin/env python3
"""
Hash Cracker - Password strength auditor

Tool to test password resistance against brute force attacks
using multiple CPU cores.
"""

import multiprocessing as mp

# Required for multiprocessing on macOS - must be before any Qt imports
if __name__ == "__main__":
    mp.set_start_method('spawn', force=True)

from gui.app import App
from PySide6.QtWidgets import QApplication
import sys


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    window = App()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
