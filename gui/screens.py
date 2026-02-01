from PySide6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QProgressBar, QComboBox,
    QFrame, QGridLayout, QSpinBox, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Signal, Qt, QTimer, Property, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QLinearGradient
import multiprocessing as mp
from collections import deque


# ================= ESTILOS GLOBALES =================

STYLE_DARK = """
QWidget {
    background: transparent;
    color: #e8eaed;
    font-family: 'Helvetica Neue';
    font-size: 14px;
}

QLineEdit, QComboBox, QSpinBox {
    background-color: #1e2233;
    border: 2px solid #2d3348;
    padding: 12px 16px;
    border-radius: 12px;
    color: #ffffff;
    font-size: 15px;
    selection-background-color: #6c5ce7;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #6c5ce7;
}

QComboBox::drop-down {
    border: none;
    padding-right: 16px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #8b8fa3;
    margin-right: 10px;
}

QComboBox QAbstractItemView {
    background-color: #1e2233;
    border: 2px solid #2d3348;
    border-radius: 8px;
    selection-background-color: #6c5ce7;
    outline: none;
}

QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6c5ce7, stop:1 #a29bfe);
    border: none;
    padding: 14px 28px;
    border-radius: 12px;
    font-weight: 600;
    font-size: 15px;
    color: #ffffff;
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #7d6ff0, stop:1 #b3acfe);
}

QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #5b4cdb, stop:1 #918af0);
}

QPushButton:disabled {
    background: #2d3348;
    color: #5a5f7a;
}

QPushButton#secondaryBtn {
    background: transparent;
    border: 2px solid #2d3348;
    color: #8b8fa3;
}

QPushButton#secondaryBtn:hover {
    border-color: #6c5ce7;
    color: #e8eaed;
}

QPushButton#dangerBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #e74c3c, stop:1 #ff6b6b);
}

QPushButton#dangerBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #f05545, stop:1 #ff7b7b);
}

QProgressBar {
    border: none;
    border-radius: 8px;
    height: 16px;
    text-align: center;
    background-color: #1e2233;
    color: transparent;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #00cec9, stop:1 #6c5ce7);
    border-radius: 8px;
}
"""


# ================= COMPONENTES CUSTOM =================

class StatCard(QFrame):
    """Tarjeta de estadística individual."""

    def __init__(self, title: str, value: str = "0", unit: str = ""):
        super().__init__()
        self.setStyleSheet("""
            StatCard {
                background-color: #1a1d2e;
                border-radius: 12px;
                border: 1px solid #2d3348;
            }
        """)
        self.setFixedHeight(65)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(2)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color: #8b8fa3; font-size: 11px;")
        layout.addWidget(self.title_label)

        value_layout = QHBoxLayout()
        value_layout.setSpacing(4)

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("color: #ffffff; font-size: 22px; font-weight: 700;")
        value_layout.addWidget(self.value_label)

        if unit:
            self.unit_label = QLabel(unit)
            self.unit_label.setStyleSheet("color: #6c5ce7; font-size: 11px;")
            self.unit_label.setAlignment(Qt.AlignBottom)
            value_layout.addWidget(self.unit_label)

        value_layout.addStretch()
        layout.addLayout(value_layout)

    def set_value(self, value: str):
        self.value_label.setText(value)


class SpeedGraph(QWidget):
    """Gráfico de velocidad en tiempo real."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(80)
        self.data = deque(maxlen=60)
        self.max_value = 1

    def add_point(self, value: float):
        self.data.append(value)
        if value > self.max_value:
            self.max_value = value * 1.2
        self.update()

    def reset(self):
        self.data.clear()
        self.max_value = 1
        self.update()

    def paintEvent(self, event):
        if len(self.data) < 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        padding = 10

        # Fondo con gradiente
        gradient = QLinearGradient(0, h, 0, 0)
        gradient.setColorAt(0, QColor("#1a1d2e"))
        gradient.setColorAt(1, QColor("#1e2233"))
        painter.fillRect(self.rect(), gradient)

        # Líneas de grid
        painter.setPen(QPen(QColor("#2d3348"), 1))
        for i in range(4):
            y = padding + (h - 2 * padding) * i / 3
            painter.drawLine(padding, int(y), w - padding, int(y))

        # Área bajo la curva
        if len(self.data) >= 2:
            from PySide6.QtGui import QPainterPath, QBrush

            path = QPainterPath()
            points = list(self.data)
            step = (w - 2 * padding) / (len(points) - 1)

            # Empezar desde abajo
            path.moveTo(padding, h - padding)

            for i, val in enumerate(points):
                x = padding + i * step
                y = h - padding - (val / self.max_value) * (h - 2 * padding)
                if i == 0:
                    path.lineTo(x, y)
                else:
                    path.lineTo(x, y)

            # Cerrar por abajo
            path.lineTo(padding + (len(points) - 1) * step, h - padding)
            path.closeSubpath()

            # Gradiente para el área
            area_gradient = QLinearGradient(0, 0, 0, h)
            area_gradient.setColorAt(0, QColor(108, 92, 231, 80))
            area_gradient.setColorAt(1, QColor(108, 92, 231, 10))
            painter.fillPath(path, QBrush(area_gradient))

            # Línea principal
            pen = QPen(QColor("#6c5ce7"), 2)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(pen)

            line_path = QPainterPath()
            for i, val in enumerate(points):
                x = padding + i * step
                y = h - padding - (val / self.max_value) * (h - 2 * padding)
                if i == 0:
                    line_path.moveTo(x, y)
                else:
                    line_path.lineTo(x, y)

            painter.drawPath(line_path)


class AnimatedProgressBar(QProgressBar):
    """Barra de progreso con animación suave."""

    def __init__(self):
        super().__init__()
        self._target_value = 0
        self._animation = QPropertyAnimation(self, b"value")
        self._animation.setDuration(200)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)

    def set_value_animated(self, value: int):
        self._animation.stop()
        self._animation.setStartValue(self.value())
        self._animation.setEndValue(value)
        self._animation.start()


# ================= PANTALLAS =================

class PasswordScreen(QWidget):
    password_entered = Signal(str, str, str)  # password, algo, engine

    def __init__(self, hashcat_available: bool = False):
        super().__init__()
        self.setStyleSheet(STYLE_DARK)
        self.hashcat_available = hashcat_available

        layout = QVBoxLayout(self)
        layout.setContentsMargins(80, 60, 80, 60)
        layout.setSpacing(0)

        layout.addStretch(2)

        # Título
        title = QLabel("Hash Cracker")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 42px; font-weight: 700; color: #ffffff;")
        layout.addWidget(title)

        layout.addSpacing(50)

        # Password con botón ojo
        pwd_row = QHBoxLayout()
        pwd_row.setSpacing(12)

        self.entry = QLineEdit()
        self.entry.setEchoMode(QLineEdit.Password)
        self.entry.setPlaceholderText("Contraseña...")
        self.entry.setFixedHeight(52)
        self.entry.setStyleSheet("""
            QLineEdit {
                background-color: #1a1d2e;
                border: 2px solid #2d3348;
                border-radius: 14px;
                padding: 0 20px;
                font-size: 16px;
            }
            QLineEdit:focus {
                border-color: #6c5ce7;
            }
        """)
        pwd_row.addWidget(self.entry)

        self.show_pwd_btn = QPushButton("👁")
        self.show_pwd_btn.setFixedSize(52, 52)
        self.show_pwd_btn.setCursor(Qt.PointingHandCursor)
        self.show_pwd_btn.setCheckable(True)
        self.show_pwd_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a1d2e;
                border: 2px solid #2d3348;
                border-radius: 14px;
                font-size: 20px;
            }
            QPushButton:hover { border-color: #6c5ce7; }
            QPushButton:checked { background-color: #6c5ce7; border-color: #6c5ce7; }
        """)
        self.show_pwd_btn.clicked.connect(self._toggle_password_visibility)
        pwd_row.addWidget(self.show_pwd_btn)

        layout.addLayout(pwd_row)
        layout.addSpacing(16)

        # Opciones en una fila
        options_row = QHBoxLayout()
        options_row.setSpacing(12)

        self.algo_combo = QComboBox()
        self.algo_combo.addItems(["MD5", "SHA1", "SHA256"])
        self.algo_combo.setFixedHeight(48)
        options_row.addWidget(self.algo_combo, 1)

        self.charset_combo = QComboBox()
        self.charset_combo.addItems(["Todos", "Alfanumérico", "Minúsculas", "Números"])
        self.charset_combo.setFixedHeight(48)
        options_row.addWidget(self.charset_combo, 2)

        self.engine_combo = QComboBox()
        if hashcat_available:
            self.engine_combo.addItems(["GPU", "CPU"])
        else:
            self.engine_combo.addItems(["CPU"])
            self.engine_combo.setEnabled(False)
        self.engine_combo.setFixedHeight(48)
        options_row.addWidget(self.engine_combo, 1)

        layout.addLayout(options_row)
        layout.addSpacing(24)

        # Botón
        self.button = QPushButton("Crackear")
        self.button.setFixedHeight(56)
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6c5ce7, stop:1 #a29bfe);
                border: none;
                border-radius: 14px;
                font-size: 18px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7d6ff0, stop:1 #b3acfe);
            }
        """)
        self.button.clicked.connect(self.on_accept)
        layout.addWidget(self.button)

        layout.addStretch(3)

        # Enter para enviar
        self.entry.returnPressed.connect(self.on_accept)

    def _toggle_password_visibility(self):
        if self.show_pwd_btn.isChecked():
            self.entry.setEchoMode(QLineEdit.Normal)
        else:
            self.entry.setEchoMode(QLineEdit.Password)

    def _get_charset_name(self) -> str:
        return ["all", "alnum", "lower", "digits"][self.charset_combo.currentIndex()]

    def _get_engine(self) -> str:
        if self.hashcat_available and self.engine_combo.currentText() == "GPU":
            return "hashcat"
        return "python"

    def on_accept(self):
        password = self.entry.text().strip()
        if password:
            self.password_entered.emit(password, self.algo_combo.currentText().lower(), self._get_engine())


class HashScreen(QWidget):
    crack_started = Signal()

    def __init__(self):
        super().__init__()
        self.setStyleSheet(STYLE_DARK)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 50, 60, 50)
        layout.setSpacing(30)

        # Header
        title = QLabel("Hash Generado")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 32px; font-weight: 700;")
        layout.addWidget(title)

        # Hash card
        hash_card = QFrame()
        hash_card.setStyleSheet("""
            QFrame {
                background-color: #13162a;
                border-radius: 16px;
                border: 1px solid #2d3348;
            }
        """)
        hash_layout = QVBoxLayout(hash_card)
        hash_layout.setContentsMargins(24, 24, 24, 24)
        hash_layout.setSpacing(12)

        self.algo_label = QLabel("MD5")
        self.algo_label.setStyleSheet("""
            color: #6c5ce7;
            font-size: 14px;
            font-weight: 600;
        """)
        hash_layout.addWidget(self.algo_label)

        self.hash_entry = QLineEdit()
        self.hash_entry.setReadOnly(True)
        self.hash_entry.setFixedHeight(50)
        self.hash_entry.setStyleSheet("""
            QLineEdit {
                background-color: #1e2233;
                border: 2px solid #2d3348;
                font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace;
                font-size: 14px;
                letter-spacing: 1px;
            }
        """)
        hash_layout.addWidget(self.hash_entry)

        layout.addWidget(hash_card)

        # Botones
        btns = QHBoxLayout()
        btns.setSpacing(16)

        copy_btn = QPushButton("Copiar Hash")
        copy_btn.setObjectName("secondaryBtn")
        copy_btn.setCursor(Qt.PointingHandCursor)
        copy_btn.clicked.connect(self.on_copy)
        btns.addWidget(copy_btn)

        crack_btn = QPushButton("Comenzar Cracking")
        crack_btn.setCursor(Qt.PointingHandCursor)
        crack_btn.clicked.connect(self.on_crack)
        btns.addWidget(crack_btn)

        layout.addLayout(btns)
        layout.addStretch()

    def set_hash(self, hash_value: str, algo: str = "MD5"):
        self.hash_entry.setText(hash_value)
        self.algo_label.setText(algo.upper())

    def on_copy(self):
        self.hash_entry.selectAll()
        self.hash_entry.copy()

    def on_crack(self):
        self.crack_started.emit()


class ProgressScreen(QWidget):
    progress_signal = Signal(int, object, object, int)  # percent, attempts (big), speed (big), eta
    finish_signal = Signal(object, float)  # result, elapsed

    def __init__(self):
        super().__init__()
        self.setStyleSheet(STYLE_DARK)
        self.speed_history = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 30, 50, 30)
        layout.setSpacing(12)

        # Header
        header_layout = QHBoxLayout()

        title = QLabel("Cracking")
        title.setStyleSheet("font-size: 24px; font-weight: 700;")
        header_layout.addWidget(title)

        header_layout.addStretch()

        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setObjectName("dangerBtn")
        self.cancel_btn.setFixedSize(100, 36)
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        header_layout.addWidget(self.cancel_btn)

        layout.addLayout(header_layout)

        # Status label
        self.status_label = QLabel("Iniciando...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #6c5ce7; font-size: 14px; font-weight: 500;")
        layout.addWidget(self.status_label)

        # Progress bar
        self.progress = AnimatedProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setFixedHeight(16)
        layout.addWidget(self.progress)

        self.percent_label = QLabel("0%")
        self.percent_label.setAlignment(Qt.AlignCenter)
        self.percent_label.setStyleSheet("color: #8b8fa3; font-size: 13px;")
        layout.addWidget(self.percent_label)

        # Stats cards
        stats_grid = QHBoxLayout()
        stats_grid.setSpacing(12)

        self.speed_card = StatCard("Velocidad", "0", "hash/s")
        stats_grid.addWidget(self.speed_card)

        self.eta_card = StatCard("Tiempo restante", "---")
        stats_grid.addWidget(self.eta_card)

        layout.addLayout(stats_grid)

        # Gráfico de velocidad
        self.speed_graph = SpeedGraph()
        self.speed_graph.setStyleSheet("""
            SpeedGraph {
                background-color: #13162a;
                border-radius: 10px;
                border: 1px solid #2d3348;
            }
        """)
        layout.addWidget(self.speed_graph)

        # Resultado
        self.result_card = QFrame()
        self.result_card.setStyleSheet("""
            QFrame {
                background-color: #13162a;
                border-radius: 12px;
                border: 1px solid #2d3348;
            }
        """)
        self.result_card.setVisible(False)

        result_layout = QVBoxLayout(self.result_card)
        result_layout.setContentsMargins(20, 16, 20, 16)
        result_layout.setSpacing(8)

        # Fila con icono y título
        result_header = QHBoxLayout()
        result_header.setSpacing(10)

        self.result_icon = QLabel()
        self.result_icon.setStyleSheet("font-size: 28px;")
        result_header.addWidget(self.result_icon)

        self.result_title = QLabel()
        self.result_title.setStyleSheet("font-size: 18px; font-weight: 600;")
        result_header.addWidget(self.result_title)

        result_header.addStretch()
        result_layout.addLayout(result_header)

        self.result_password = QLabel()
        self.result_password.setAlignment(Qt.AlignCenter)
        self.result_password.setStyleSheet("""
            font-family: 'Menlo', monospace;
            font-size: 20px;
            color: #00cec9;
            padding: 12px;
            background-color: #1e2233;
            border-radius: 8px;
        """)
        self.result_password.setVisible(False)
        result_layout.addWidget(self.result_password)

        self.result_stats = QLabel()
        self.result_stats.setStyleSheet("color: #8b8fa3; font-size: 12px;")
        result_layout.addWidget(self.result_stats)

        layout.addWidget(self.result_card)

        layout.addStretch()

        # Conexiones
        self.progress_signal.connect(self.update_progress)
        self.finish_signal.connect(self.finish)

        # Timer para actualizar gráfico
        self.graph_timer = QTimer()
        self.graph_timer.timeout.connect(self._update_graph)
        self.last_speed = 0

    def _format_number(self, n: int) -> str:
        if n >= 1_000_000_000:
            return f"{n / 1_000_000_000:.2f}B"
        elif n >= 1_000_000:
            return f"{n / 1_000_000:.2f}M"
        elif n >= 1_000:
            return f"{n / 1_000:.1f}K"
        return str(n)

    def _format_eta(self, seconds: int) -> str:
        if seconds < 0 or seconds > 86400 * 365:
            return "---"
        if seconds < 60:
            return f"{seconds}s"
        minutes = seconds // 60
        if minutes < 60:
            return f"{minutes}m {seconds % 60}s"
        hours = minutes // 60
        if hours < 24:
            return f"{hours}h {minutes % 60}m"
        days = hours // 24
        return f"{days}d {hours % 24}h"

    def _update_graph(self):
        self.speed_graph.add_point(self.last_speed)

    def reset(self):
        self.progress.setValue(0)
        self.percent_label.setText("0%")
        self.status_label.setText("Iniciando...")
        self.status_label.setStyleSheet("color: #6c5ce7; font-size: 15px; font-weight: 500;")
        self.speed_card.set_value("0")
        self.eta_card.set_value("---")
        self.result_card.setVisible(False)
        self.result_password.setVisible(False)
        self.speed_graph.reset()
        self.cancel_btn.setVisible(True)
        self.graph_timer.start(500)

    def update_progress(self, percent: int, attempts: int, speed: float, eta: int):
        self.progress.set_value_animated(percent)
        self.percent_label.setText(f"{percent}%")
        self.speed_card.set_value(self._format_number(int(speed)))
        self.eta_card.set_value(self._format_eta(eta))
        self.last_speed = speed

        # Actualizar status con info útil
        self.status_label.setText(f"Probando combinaciones... {self._format_number(attempts)} intentos")

    def finish(self, result, elapsed: float):
        self.graph_timer.stop()
        self.cancel_btn.setVisible(False)
        self.result_card.setVisible(True)

        if result.success:
            self.progress.setValue(100)
            self.percent_label.setText("100%")
            self.status_label.setText("¡Encontrada!")
            self.status_label.setStyleSheet("color: #00cec9; font-size: 14px; font-weight: 500;")
            self.result_icon.setText("✓")
            self.result_icon.setStyleSheet("font-size: 28px; color: #00cec9;")
            self.result_title.setText("Contraseña encontrada")
            self.result_title.setStyleSheet("font-size: 18px; font-weight: 600; color: #00cec9;")
            self.result_password.setText(result.password)
            self.result_password.setVisible(True)
        elif getattr(result, 'cancelled', False):
            self.status_label.setText("Cancelado")
            self.status_label.setStyleSheet("color: #f39c12; font-size: 14px; font-weight: 500;")
            self.result_icon.setText("⏹")
            self.result_icon.setStyleSheet("font-size: 28px; color: #f39c12;")
            self.result_title.setText("Proceso cancelado")
            self.result_title.setStyleSheet("font-size: 18px; font-weight: 600; color: #f39c12;")
            self.result_password.setVisible(False)
        else:
            self.progress.setValue(100)
            self.percent_label.setText("100%")
            self.status_label.setText("Completado")
            self.status_label.setStyleSheet("color: #e74c3c; font-size: 14px; font-weight: 500;")
            self.result_icon.setText("✗")
            self.result_icon.setStyleSheet("font-size: 28px; color: #e74c3c;")
            self.result_title.setText("No encontrada")
            self.result_title.setStyleSheet("font-size: 18px; font-weight: 600; color: #e74c3c;")
            self.result_password.setVisible(False)

        avg_speed = result.attempts / elapsed if elapsed > 0 else 0
        self.result_stats.setText(
            f"{self._format_number(result.attempts)} intentos  •  "
            f"{elapsed:.2f}s  •  "
            f"{self._format_number(int(avg_speed))} hash/s"
        )
