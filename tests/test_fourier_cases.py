import cmath
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from app.models.signal_model import Signal
from app.services.signal_io import load_signal_from_txt
from app.services.signal_operations import fourier_transform


CASES = Path(__file__).resolve().parents[1] / "Test Cases Fourier"


def read_coefficients(path, signal):
    with ZipFile(path) as document:
        root = ElementTree.fromstring(document.read("word/document.xml"))

    # Both documents start at bin 1. Bin 0 is the sum of the time samples.
    coefficients = [complex(sum(signal.values))]
    for paragraph in root.findall(".//{*}p"):
        line = "".join(node.text or "" for node in paragraph.findall(".//{*}t")).strip()
        if line:
            amplitude, phase = (float(field.rstrip("f")) for field in line.split())
            coefficients.append(cmath.rect(amplitude, phase))
    assert len(coefficients) == signal.sample_count
    return coefficients


def test_dft_against_supplied_spectrum():
    signal = load_signal_from_txt(CASES / "DFT/input_Signal_DFT.txt")
    expected = read_coefficients(CASES / "DFT/Output_Signal_DFT_A,Phase.docx", signal)
    spectrum = fourier_transform(signal, sampling_frequency=8)
    assert spectrum.metadata["fourier_coefficients"] == pytest.approx(expected, rel=0, abs=1e-12)


def test_idft_from_supplied_spectrum():
    expected = load_signal_from_txt(CASES / "DFT/input_Signal_DFT.txt")
    coefficients = read_coefficients(CASES / "IDFT/Input_Signal_IDFT_A,Phase.docx", expected)
    spectrum = Signal(
        name="Supplied spectrum",
        indices=list(range(len(coefficients))),
        values=[abs(value) for value in coefficients],
        metadata={
            "fourier_transform": "dft",
            "fourier_coefficients": coefficients,
            "original_indices": expected.indices,
        },
    )
    reconstructed = fourier_transform(spectrum, inverse=True)
    assert reconstructed.values.tolist() == pytest.approx(expected.values.tolist(), rel=0, abs=1e-12)
