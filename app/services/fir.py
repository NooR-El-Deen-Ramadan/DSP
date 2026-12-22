from math import cos, pi, sin
from pathlib import Path

from app.models.signal_model import Signal
from app.services.signal_operations import _dft, convolve_signals


def read_specs(path):
    data = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            key, value = line.split("=", 1)
            data[key.strip().lower()] = value.strip()
    try:
        kind = data["filtertype"].lower()
        if kind not in ("low pass", "high pass", "band pass", "band stop"):
            raise ValueError("Unknown filter type in specifications.")
        band = kind in ("band pass", "band stop")
        return dict(kind=kind, fs=float(data["fs"]), attenuation=float(data["stopbandattenuation"]),
                    transition=float(data["transitionband"]), f1=float(data["f1" if band else "fc"]),
                    f2=float(data["f2"]) if band else None)
    except KeyError as exc:
        raise ValueError(f"Missing filter specification: {exc}") from exc


def choose_window(attenuation):
    if not 0 < attenuation <= 74:
        raise ValueError("Stopband attenuation must be above 0 and at most 74 dB.")
    if attenuation <= 21:
        return "Rectangular", 0.9
    if attenuation <= 44:
        return "Hann", 3.1
    if attenuation <= 53:
        return "Hamming", 3.3
    return "Blackman", 5.5


def window_value(window, n, size):
    if window == "Rectangular":
        return 1
    if window == "Hann":
        return 0.5 + 0.5 * cos(2 * pi * n / size)
    if window == "Hamming":
        return 0.54 + 0.46 * cos(2 * pi * n / size)
    angle = 2 * pi * n / (size - 1)
    return 0.42 + 0.5 * cos(angle) + 0.08 * cos(2 * angle)


def low_pass(fc, n):
    if n == 0:
        return 2 * fc
    return sin(2 * pi * fc * n) / (pi * n)


def design_fir(kind, fs, attenuation, transition, f1, f2=None):
    if kind not in ("low pass", "high pass", "band pass", "band stop"):
        raise ValueError("Unknown filter type.")
    if not 0 < transition < fs / 2 or not 0 < f1 < fs / 2:
        raise ValueError("Use positive frequencies below half the sampling frequency.")

    window, factor = choose_window(attenuation)
    # Take the first odd integer at or above the required length.
    length = factor * fs / transition
    size = int(length)
    if size < length:
        size += 1
    if size % 2 == 0:
        size += 1

    offset = transition / 2
    # Move each specified edge to the middle of its transition band.
    if kind in ("high pass", "band pass"):
        offset = -offset
    left = (f1 + offset) / fs
    if not 0 < left < 0.5:
        raise ValueError("Adjusted cutoff is outside the valid frequency range.")
    if kind in ("band pass", "band stop"):
        if f2 is None or not f1 < f2 < fs / 2:
            raise ValueError("F2 must be above F1 and below half the sampling frequency.")
        right = (f2 - offset) / fs
        if not left < right < 0.5:
            raise ValueError("Invalid adjusted band edges. Check the transition width.")

    half = size // 2
    taps = []
    for n in range(-half, half + 1):
        impulse = 1 if n == 0 else 0
        if kind == "low pass":
            ideal = low_pass(left, n)
        elif kind == "high pass":
            ideal = impulse - low_pass(left, n)
        elif kind == "band pass":
            ideal = low_pass(right, n) - low_pass(left, n)
        else:
            ideal = impulse - low_pass(right, n) + low_pass(left, n)
        taps.append(ideal * window_value(window, n, size))

    return Signal(f"{kind} ({window}, N={size})", list(range(-half, half + 1)), taps, fs)


def apply_fir(signal, taps, frequency_domain=False):
    if signal.sample_count == 0:
        raise ValueError("Select a nonempty input signal.")
    for i in range(1, signal.sample_count):
        if signal.indices[i] != signal.indices[i - 1] + 1:
            raise ValueError("FIR filtering needs consecutive sample indices.")

    if not frequency_domain:
        result = convolve_signals(signal, taps, f"{signal.name} - {taps.name} (direct)")
        result.sampling_frequency = taps.sampling_frequency
        return result

    # Pad both inputs to the full linear convolution length before taking the DFT.
    size = signal.sample_count + taps.sample_count - 1
    x = signal.values.tolist() + [0] * (size - signal.sample_count)
    h = taps.values.tolist() + [0] * (size - taps.sample_count)
    X = _dft(x)
    H = _dft(h)
    product = []
    for i in range(size):
        product.append(X[i] * H[i])

    values = []
    for sample in _dft(product, inverse=True):
        values.append(sample.real)
    start = int(signal.indices[0] + taps.indices[0])
    return Signal(f"{signal.name} - {taps.name} (DFT)", list(range(start, start + size)),
                  values, taps.sampling_frequency)
