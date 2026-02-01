#!/usr/bin/env python3
"""
Hash Cracker - Auditor de fortaleza de contraseñas

Herramienta para probar la resistencia de contraseñas contra ataques
de fuerza bruta utilizando múltiples cores de CPU.
"""

import multiprocessing as mp

# Necesario para multiprocessing en macOS - debe estar antes de cualquier import de Qt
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
