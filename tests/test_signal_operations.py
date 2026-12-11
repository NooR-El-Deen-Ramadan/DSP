import numpy as np
import pytest

from app.models.signal_model import Signal
from app.services.signal_operations import (
    add_signals,
    convolve_signals,
    first_derivative,
    fourier_transform,
    fold_signal,
    moving_average,
    multiply_signal,
    quantize_signal,
    second_derivative,
    shift_signal,
    subtract_signals,
)


def test_add_signals_with_matching_indices():
    s1 = Signal(name="s1", indices=[0, 1, 2], values=[1, 2, 3])
    s2 = Signal(name="s2", indices=[0, 1, 2], values=[4, 5, 6])

    result = add_signals([s1, s2])

    assert list(result.indices) == [0, 1, 2]
    assert result.values.tolist() == [5, 7, 9]


def test_add_signals_with_different_indices_and_missing_samples():
    s1 = Signal(name="s1", indices=[0, 1, 2], values=[1, 2, 3])
    s2 = Signal(name="s2", indices=[1, 2, 3], values=[10, 20, 30])

    result = add_signals([s1, s2])

    assert list(result.indices) == [0, 1, 2, 3]
    assert result.values.tolist() == [1, 12, 23, 30]


def test_add_three_signals():
    s1 = Signal(name="s1", indices=[0, 2], values=[1, 3])
    s2 = Signal(name="s2", indices=[0, 1], values=[2, 4])
    s3 = Signal(name="s3", indices=[1, 2], values=[5, 6])

    result = add_signals([s1, s2, s3])

    assert list(result.indices) == [0, 1, 2]
    assert result.values.tolist() == [3, 9, 9]


def test_scalar_multiplication():
    signal = Signal(name="x", indices=[-1, 0, 1], values=[1.0, 2.0, 3.0])

    scaled = multiply_signal(signal, 2.5)
    reduced = multiply_signal(signal, 0.5)
    negated = multiply_signal(signal, -1)
    zeroed = multiply_signal(signal, 0)

    np.testing.assert_allclose(scaled.values, [2.5, 5.0, 7.5])
    np.testing.assert_allclose(reduced.values, [0.5, 1.0, 1.5])
    np.testing.assert_allclose(negated.values, [-1.0, -2.0, -3.0])
    np.testing.assert_allclose(zeroed.values, [0.0, 0.0, 0.0])


def test_subtract_signals():
    s1 = Signal(name="a", indices=[0, 1, 2], values=[5, 7, 9])
    s2 = Signal(name="b", indices=[1, 2, 3], values=[1, 2, 3])

    result = subtract_signals(s1, s2)

    assert list(result.indices) == [0, 1, 2, 3]
    assert result.values.tolist() == [5, 6, 7, -3]


def test_shift_signal_delay_and_advance():
    s = Signal(name="x", indices=[0, 1, 2], values=[1, 2, 3])

    delayed = shift_signal(s, 2, "delay")
    advanced = shift_signal(s, 2, "advance")
    zero_shift = shift_signal(s, 0, "delay")

    assert list(delayed.indices) == [2, 3, 4]
    assert delayed.values.tolist() == [1, 2, 3]
    assert list(advanced.indices) == [-2, -1, 0]
    assert advanced.values.tolist() == [1, 2, 3]
    assert list(zero_shift.indices) == [0, 1, 2]


def test_shift_signal_with_negative_and_nonconsecutive_indices():
    s = Signal(name="x", indices=[-2, 0, 3], values=[4, 5, 6])

    delayed = shift_signal(s, 2, "delay")

    assert list(delayed.indices) == [0, 2, 5]
    assert delayed.values.tolist() == [4, 5, 6]


def test_fold_signal():
    s = Signal(name="x", indices=[-2, -1, 0, 1, 2], values=[1, 2, 3, 4, 5])

    folded = fold_signal(s)

    assert list(folded.indices) == [-2, -1, 0, 1, 2]
    assert folded.values.tolist() == [5, 4, 3, 2, 1]


def test_fold_signal_with_zero_index():
    s = Signal(name="x", indices=[-1, 0, 2], values=[10, 20, 30])

    folded = fold_signal(s)

    assert list(folded.indices) == [-2, 0, 1]
    assert folded.values.tolist() == [30, 20, 10]


def test_quantize_signal_uniformly_maps_samples_to_level_midpoints():
    signal = Signal(name="input", indices=[-2, -1, 0, 1, 2], values=[-1, -0.5, 0, 0.5, 1])

    result = quantize_signal(signal, levels=4, name="quantized")

    assert result.name == "quantized"
    assert result.indices.tolist() == signal.indices.tolist()
    np.testing.assert_allclose(result.values, [-0.75, -0.25, 0.25, 0.75, 0.75])
    assert result.metadata["quantization_levels"] == 4
    assert result.metadata["quantization_step"] == pytest.approx(0.5)
    assert result.metadata["quantization_codes"] == [0, 1, 2, 3, 3]
    assert result.metadata["quantization_binary_codes"] == ["00", "01", "10", "11", "11"]
    np.testing.assert_allclose(result.metadata["quantization_errors"], [-0.25, -0.25, -0.25, -0.25, 0.25])
    assert signal.values.tolist() == [-1, -0.5, 0, 0.5, 1]


def test_quantize_signal_handles_constant_signal_without_changing_samples():
    signal = Signal(name="constant", indices=[0, 1], values=[3.5, 3.5])

    result = quantize_signal(signal, levels=8)

    np.testing.assert_allclose(result.values, [3.5, 3.5])
    assert result.metadata["quantization_step"] == 0
    assert result.metadata["quantization_codes"] == [0, 0]
    assert result.metadata["quantization_errors"] == [0.0, 0.0]


@pytest.mark.parametrize("levels", [0, 1])
def test_quantize_signal_requires_at_least_two_levels(levels):
    signal = Signal(name="input", indices=[0], values=[1])

    with pytest.raises(ValueError, match="at least two"):
        quantize_signal(signal, levels)


def test_quantize_signal_rejects_empty_or_non_finite_signal():
    with pytest.raises(ValueError, match="empty"):
        quantize_signal(Signal(name="empty"), levels=2)
    with pytest.raises(ValueError, match="finite"):
        quantize_signal(Signal(name="invalid", indices=[0], values=[np.nan]), levels=2)


def test_moving_average_basic():
    s = Signal(name="x", indices=[0, 1, 2, 3], values=[1.0, 3.0, 5.0, 7.0])
    res = moving_average(s, window_size=2)
    assert list(res.indices) == [0, 1, 2]
    np.testing.assert_allclose(res.values, [2.0, 4.0, 6.0])


def test_first_derivative_basic():
    s = Signal(name="x", indices=[-1, 0, 1, 2], values=[10.0, 12.0, 15.0, 11.0])
    res = first_derivative(s)
    assert list(res.indices) == [-1, 0, 1]
    np.testing.assert_allclose(res.values, [2.0, 3.0, -4.0])


def test_second_derivative_basic():
    s = Signal(name="x", indices=[0, 1, 2, 3], values=[1.0, 4.0, 9.0, 16.0])
    # x(n+1) - 2x(n) + x(n-1): for n=1: 9 - 8 + 1 = 2; for n=2: 16 - 18 + 9 = 7? Wait: 16 - 2*9 + 4 = 16 - 18 + 4 = 2!
    res = second_derivative(s)
    assert list(res.indices) == [0, 1]
    np.testing.assert_allclose(res.values, [2.0, 2.0])


def test_convolve_signals_basic():
    s1 = Signal(name="s1", indices=[0, 1], values=[1.0, 2.0])
    s2 = Signal(name="s2", indices=[1, 2], values=[3.0, 4.0])
    res = convolve_signals(s1, s2)
    assert list(res.indices) == [1, 2, 3]
    # y[1] = 1*3 = 3
    # y[2] = 1*4 + 2*3 = 10
    # y[3] = 2*4 = 8
    np.testing.assert_allclose(res.values, [3.0, 10.0, 8.0])


def test_fourier_transform_provides_frequency_amplitude_phase_and_reconstructs_signal():
    signal = Signal(name="input", indices=[-2, -1, 0, 1], values=[1.0, 2.0, -1.0, 0.5])

    spectrum = fourier_transform(signal, sampling_frequency=8.0)

    assert spectrum.signal_type == "fourier_spectrum"
    np.testing.assert_allclose(spectrum.metadata["frequency_hz"], [-4.0, -2.0, 0.0, 2.0])
    np.testing.assert_allclose(spectrum.metadata["amplitudes"], np.abs(np.fft.fftshift(np.fft.fft(signal.values))))
    np.testing.assert_allclose(spectrum.metadata["phases"], np.angle(np.fft.fftshift(np.fft.fft(signal.values))))

    reconstructed = fourier_transform(spectrum, inverse=True)

    assert reconstructed.indices.tolist() == signal.indices.tolist()
    np.testing.assert_allclose(reconstructed.values, signal.values, atol=1e-12)


def test_fourier_transform_requires_valid_sampling_frequency_and_spectrum_for_inverse():
    signal = Signal(name="input", indices=[0, 1], values=[1.0, 2.0])
    for sampling_frequency in (None, 0, -1, float("inf")):
        with pytest.raises(ValueError, match="Sampling frequency"):
            fourier_transform(signal, sampling_frequency=sampling_frequency)

    with pytest.raises(ValueError, match="Fourier spectrum"):
        fourier_transform(signal, inverse=True)

