from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog,
    QFormLayout, QMessageBox, QPushButton,
)

from app.services.fir import read_specs


def number(value):
    field = QDoubleSpinBox()
    field.setDecimals(4)
    field.setRange(0, 1_000_000_000)
    field.setValue(value)
    return field


def add_buttons(dialog, form):
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)


class CorrelationDialog(QDialog):
    def __init__(self, signals, parent):
        super().__init__(parent)
        self.setWindowTitle("Correlation and time delay")
        form = QFormLayout(self)
        self.first = QComboBox()
        self.second = QComboBox()
        for signal in signals:
            self.first.addItem(signal.name)
            self.second.addItem(signal.name)
        if len(signals) > 1:
            self.second.setCurrentIndex(1)
        self.shift = QComboBox()
        self.shift.addItems(["Periodic (wrap)", "Non-periodic (zero fill)"])
        self.mode = QComboBox()
        self.mode.addItems(["Normalized", "Unnormalized"])
        self.fs = number(signals[0].sampling_frequency or 0)
        self.fs.setSpecialValueText("Skip delay")
        form.addRow("First signal", self.first)
        form.addRow("Second signal", self.second)
        form.addRow("Shift", self.shift)
        form.addRow("Correlation", self.mode)
        form.addRow("Sampling rate (Hz)", self.fs)
        add_buttons(self, form)

        def set_shift(index):
            periodic = signals[index].metadata.get("is_periodic", 1)
            self.shift.setCurrentIndex(0 if periodic else 1)

        self.second.currentIndexChanged.connect(set_shift)
        set_shift(self.second.currentIndex())


class FIRDialog(QDialog):
    def __init__(self, signals, parent):
        super().__init__(parent)
        self.setWindowTitle("FIR filter design")
        self.setMinimumWidth(410)
        form = QFormLayout(self)
        load = QPushButton("Load filter specifications from TXT")
        load.clicked.connect(self.load_specs)
        form.addRow(load)
        self.source = QComboBox()
        self.source.addItem("Coefficients only")
        for signal in signals:
            self.source.addItem(signal.name)
        form.addRow("Input", self.source)
        self.kind = QComboBox()
        self.kind.addItems(["Low pass", "High pass", "Band pass", "Band stop"])
        form.addRow("Filter", self.kind)
        self.fs = number(8000)
        self.attenuation = number(50)
        self.transition = number(500)
        self.f1 = number(1500)
        self.f2 = number(2500)
        form.addRow("Sampling rate (Hz)", self.fs)
        form.addRow("Stopband attenuation (dB)", self.attenuation)
        form.addRow("Transition width (Hz)", self.transition)
        form.addRow("Cutoff / F1 (Hz)", self.f1)
        form.addRow("F2 (Hz)", self.f2)
        self.f2.setEnabled(False)
        self.kind.currentIndexChanged.connect(lambda i: self.f2.setEnabled(i >= 2))
        self.method = QComboBox()
        self.method.addItems(["Both", "Direct convolution", "DFT / IDFT"])
        self.method.setEnabled(False)
        self.source.currentIndexChanged.connect(lambda i: self.method.setEnabled(i > 0))
        form.addRow("Method", self.method)
        add_buttons(self, form)

    def load_specs(self):
        path, _ = QFileDialog.getOpenFileName(self, "Filter specifications", "", "Text (*.txt)")
        if not path:
            return
        try:
            spec = read_specs(path)
            self.kind.setCurrentText(spec["kind"].capitalize())
            self.fs.setValue(spec["fs"])
            self.attenuation.setValue(spec["attenuation"])
            self.transition.setValue(spec["transition"])
            self.f1.setValue(spec["f1"])
            self.f2.setValue(spec["f2"] or 0)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Filter specifications", str(exc))
