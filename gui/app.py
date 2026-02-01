import sys
import hashlib
import time
import multiprocessing as mp
import threading

from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget
from PySide6.QtCore import QThread, Signal, QObject

from auditor.hash_bruteforce import brute_force_hash_parallel, brute_force_hash, CrackResult
from auditor.hashcat_engine import crack_with_hashcat, is_hashcat_available, HashcatResult
from auditor.charset import get_charset
from auditor.metrics import search_space_size
from .screens import PasswordScreen, ProgressScreen


class CrackWorker(QObject):
    """Worker que ejecuta el cracking en un hilo separado."""
    progress = Signal(int, object, object, int)  # percent, attempts (big), speed (big), eta
    finished = Signal(object, float)  # result, elapsed

    def __init__(self):
        super().__init__()
        self._stop_flag = threading.Event()
        self.target_hash = ""
        self.algo = "md5"
        self.charset = ""
        self.charset_name = "all"
        self.min_len = 1
        self.max_len = 4
        self.total = 0
        self.engine = "python"

    def should_stop(self) -> bool:
        return self._stop_flag.is_set()

    def stop(self):
        self._stop_flag.set()

    def run(self):
        self._stop_flag.clear()
        start = time.time()

        def progress_cb(attempts, speed):
            if self._stop_flag.is_set():
                return

            if self.total > 0:
                percent = min(int((attempts / self.total) * 100), 99)
            else:
                percent = 0
            eta = int((self.total - attempts) / speed) if speed > 0 else 0
            self.progress.emit(percent, attempts, speed, eta)

        try:
            if self.engine == "hashcat":
                result = crack_with_hashcat(
                    target_hash=self.target_hash,
                    algo=self.algo,
                    charset_name=self.charset_name,
                    min_len=self.min_len,
                    max_len=self.max_len,
                    progress_callback=progress_cb,
                    should_stop=self.should_stop,
                )
                result = CrackResult(
                    success=result.success,
                    password=result.password,
                    attempts=result.attempts,
                    elapsed=result.elapsed,
                    speed=result.speed,
                    cancelled=result.cancelled
                )
            else:
                use_parallel = self.total > 500_000

                if use_parallel:
                    result = brute_force_hash_parallel(
                        target_hash=self.target_hash,
                        algo=self.algo,
                        charset=self.charset,
                        min_len=self.min_len,
                        max_len=self.max_len,
                        progress_callback=progress_cb,
                        should_stop=self.should_stop,
                    )
                else:
                    result = brute_force_hash(
                        target_hash=self.target_hash,
                        algo=self.algo,
                        charset=self.charset,
                        min_len=self.min_len,
                        max_len=self.max_len,
                        progress_callback=progress_cb,
                        should_stop=self.should_stop,
                    )
        except Exception as e:
            print(f"Error in worker: {e}")
            result = CrackResult(
                success=False,
                attempts=0,
                elapsed=0,
                speed=0,
                cancelled=True
            )

        elapsed = time.time() - start
        self.finished.emit(result, elapsed)


class App(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Hash Cracker")
        self.resize(900, 680)
        self.setMinimumSize(800, 600)

        self.setStyleSheet("""
            QMainWindow, QStackedWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0a0d1a, stop:1 #12162e);
            }
        """)

        # Detectar hashcat
        self.hashcat_available = is_hashcat_available()

        # Estado
        self.algo = "md5"
        self.charset_name = "all"
        self.min_len = 1
        self.max_len = 4
        self.current_hash = None
        self.cracking = False
        self.engine = "hashcat" if self.hashcat_available else "python"

        # Stack
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # Screens (solo 2: entrada y progreso)
        self.password_screen = PasswordScreen(hashcat_available=self.hashcat_available)
        self.progress_screen = ProgressScreen()

        self.stack.addWidget(self.password_screen)
        self.stack.addWidget(self.progress_screen)

        # Worker thread
        self.worker = None
        self.worker_thread = None

        # Señales
        self.password_screen.password_entered.connect(self.on_password_entered)
        self.progress_screen.cancel_btn.clicked.connect(self.on_cancel)

        self.show_password_screen()

    def show_password_screen(self):
        self.stack.setCurrentWidget(self.password_screen)

    def show_progress_screen(self):
        self.stack.setCurrentWidget(self.progress_screen)

    def on_password_entered(self, password: str, algo: str, engine: str):
        if self.cracking:
            return

        self.algo = algo
        self.min_len = 1
        self.max_len = len(password)
        self.charset_name = self.password_screen._get_charset_name()
        self.engine = engine

        # Generar hash
        if algo == "md5":
            self.current_hash = hashlib.md5(password.encode()).hexdigest()
        elif algo == "sha1":
            self.current_hash = hashlib.sha1(password.encode()).hexdigest()
        elif algo == "sha256":
            self.current_hash = hashlib.sha256(password.encode()).hexdigest()

        # Ir directo a crackear
        self._start_cracking()

    def _start_cracking(self):
        self.cracking = True
        self.show_progress_screen()
        self.progress_screen.reset()

        charset = get_charset(self.charset_name)
        total = search_space_size(len(charset), self.min_len, self.max_len)

        # Crear worker y thread
        self.worker = CrackWorker()
        self.worker.target_hash = self.current_hash
        self.worker.algo = self.algo
        self.worker.charset = charset
        self.worker.charset_name = self.charset_name
        self.worker.min_len = self.min_len
        self.worker.max_len = self.max_len
        self.worker.total = total
        self.worker.engine = self.engine

        self.worker_thread = QThread()
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.progress_screen.progress_signal.emit)
        self.worker.finished.connect(self._on_crack_finished)

        self.worker_thread.start()

    def _on_crack_finished(self, result: CrackResult, elapsed: float):
        self.cracking = False
        self.progress_screen.finish_signal.emit(result, elapsed)

        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait(1000)
            self.worker_thread = None
            self.worker = None

    def on_cancel(self):
        if self.worker:
            self.worker.stop()

    def closeEvent(self, event):
        if self.worker:
            self.worker.stop()

        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.quit()
            if not self.worker_thread.wait(2000):
                self.worker_thread.terminate()
                self.worker_thread.wait(500)

        event.accept()


def run():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    window = App()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    mp.set_start_method('spawn', force=True)
    run()
