from __future__ import annotations

import pathlib
from dataclasses import dataclass

from PySide6 import QtCore, QtWidgets

from .pipeline import GenerationSettings, generate_video


@dataclass
class UiState:
    output_path: pathlib.Path


class MainWindow(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Kurzgen Studio")
        self.resize(960, 720)

        self.script_input = QtWidgets.QTextEdit()
        self.script_input.setPlaceholderText("Pega aquí tu guion completo...")

        self.output_path = QtWidgets.QLineEdit(str(pathlib.Path.cwd() / "output.mp4"))
        self.output_button = QtWidgets.QPushButton("Elegir...")

        self.voice_name = QtWidgets.QLineEdit("es-MX-DaliaNeural")
        self.use_tts = QtWidgets.QCheckBox("Generar voz con TTS")
        self.use_tts.setChecked(True)

        self.enable_subtitles = QtWidgets.QCheckBox("Crear subtítulos .srt")
        self.enable_subtitles.setChecked(True)

        self.enable_hw = QtWidgets.QCheckBox("Usar aceleración por hardware si existe")
        self.enable_hw.setChecked(True)

        self.seed_input = QtWidgets.QLineEdit("auto")
        self.seed_input.setToolTip("Usa un número fijo para reproducibilidad o 'auto'.")

        self.status_output = QtWidgets.QTextEdit()
        self.status_output.setReadOnly(True)

        self.generate_button = QtWidgets.QPushButton("Generar video")

        self._layout()
        self._connect_signals()

    def _layout(self) -> None:
        form = QtWidgets.QFormLayout()
        form.addRow("Guion", self.script_input)

        output_row = QtWidgets.QHBoxLayout()
        output_row.addWidget(self.output_path)
        output_row.addWidget(self.output_button)
        form.addRow("Salida", output_row)

        form.addRow("Voz (TTS)", self.voice_name)
        form.addRow("Semilla", self.seed_input)
        form.addRow("Opciones", self.use_tts)
        form.addRow("", self.enable_subtitles)
        form.addRow("", self.enable_hw)

        form.addRow("Estado", self.status_output)
        form.addRow("", self.generate_button)

        self.setLayout(form)

    def _connect_signals(self) -> None:
        self.output_button.clicked.connect(self._choose_output)
        self.generate_button.clicked.connect(self._start_generation)

    def _choose_output(self) -> None:
        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Guardar video",
            str(pathlib.Path.cwd()),
            "Video (*.mp4)",
        )
        if file_path:
            self.output_path.setText(file_path)

    def _start_generation(self) -> None:
        script_text = self.script_input.toPlainText().strip()
        if not script_text:
            self._log("❗ El guion está vacío.")
            return

        output_path = pathlib.Path(self.output_path.text()).expanduser().resolve()
        seed_value = self.seed_input.text().strip() or "auto"

        settings = GenerationSettings(
            output_path=output_path,
            voice_name=self.voice_name.text().strip(),
            use_tts=self.use_tts.isChecked(),
            subtitles=self.enable_subtitles.isChecked(),
            use_hw_accel=self.enable_hw.isChecked(),
            seed=seed_value,
        )

        self._log("⏳ Generando video... esto puede tardar unos minutos.")
        QtWidgets.QApplication.processEvents()

        try:
            report = generate_video(script_text, settings, self._log)
        except Exception as exc:  # noqa: BLE001
            self._log(f"❌ Error: {exc}")
            return

        self._log("✅ Video listo.")
        self._log(report)

    def _log(self, message: str) -> None:
        self.status_output.append(message)


def run_app() -> None:
    app = QtWidgets.QApplication()
    window = MainWindow()
    window.show()
    app.exec()
