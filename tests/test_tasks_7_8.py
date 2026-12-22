from pathlib import Path

import pytest

from app.services.correlation import correlation, time_delay, classify, read_eog
from app.services.fir import design_fir, apply_fir, read_specs
from app.services.signal_io import load_signal_from_txt, export_signal_to_txt
from app.services.signal_operations import compare_signals

LAB7 = Path(__file__).parent / "testcases_lab7"
LAB8 = Path(__file__).parent / "testcases_lab8"


def pair(folder, prefix):
    x = load_signal_from_txt(folder / f"{prefix}_input signal1.txt")
    y = load_signal_from_txt(folder / f"{prefix}_input signal2.txt")
    return correlation(x.values.tolist(), y.values.tolist())


def test_periodic():
    folder = LAB7 / "Point1 Correlation"
    values = pair(folder, "Corr")
    passed, message = compare_signals(folder / "CorrOutput.txt", (range(5), values), 1e-7)
    assert passed, message


def test_nonperiodic():
    assert correlation([4, 3, 1, 6], [5, 2, 3, 0], False, False) == [7.25, 4.25, 3, 0]


def test_delay():
    assert time_delay(pair(LAB7 / "Point2 Time analysis", "TD"), 100) == (5, 0.05)
    assert time_delay([0.5, -0.9], 10) == (1, 0.1)


def test_classification():
    folder = LAB7 / "point3 Files"
    for file, label in [("Test1.txt", "Up"), ("Test2.txt", "Down")]:
        test = read_eog(folder / "Test Signals" / file)
        assert classify(test, folder / "Class 1", folder / "Class 2")[0] == label


@pytest.mark.parametrize("case", [1, 3, 5, 7])
def test_coefficients(case, tmp_path):
    folder = LAB8 / f"Testcase {case}"
    taps = design_fir(**read_specs(folder / "Filter Specifications.txt"))
    export_signal_to_txt(taps, tmp_path / "h.txt", format_3_line=True)
    saved = load_signal_from_txt(tmp_path / "h.txt")
    passed, message = compare_signals(next(folder.glob("*Coefficients.txt")), saved, 1e-7)
    assert passed, message


@pytest.mark.parametrize("case", [2, 4, 6, 8])
def test_filtered_ecg(case):
    folder = LAB8 / f"Testcase {case}"
    taps = design_fir(**read_specs(folder / "Filter Specifications.txt"))
    x = load_signal_from_txt(folder / "ecg400.txt")
    direct = apply_fir(x, taps)
    dft = apply_fir(x, taps, frequency_domain=True)
    for result in (direct, dft):
        passed, message = compare_signals(next(folder.glob("*filtered.txt")), result)
        assert passed, message
    passed, message = compare_signals(direct, dft, 1e-9)
    assert passed, message


def test_invalid_inputs():
    with pytest.raises(ValueError):
        correlation([0], [1])
    with pytest.raises(ValueError):
        time_delay([1], 0)
    with pytest.raises(ValueError):
        design_fir("band stop", 1000, 60, 100, 150, 200)
