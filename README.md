# Signal Processing Framework

A desktop signal-processing application built with Python 3.11+, PySide6, NumPy, and Matplotlib. It is designed for academic coursework and allows users to generate, visualize, and manipulate discrete-time signals while keeping the mathematics explicit and reproducible.

## Features

- Load discrete-time signals from TXT files
- Export signals to TXT files
- Generate sine and cosine signals with configurable amplitude, phase, frequency, sampling rate, and duration
- Plot one or two signals simultaneously in the same workspace
- Switch between discrete and continuous-style visualization
- Perform signal operations including addition, subtraction, scalar multiplication, shifting, and folding
- Uniformly quantize samples by specifying either the number of bits or quantization levels
- Apply the DFT to a signal using a user-entered sampling frequency, view its frequency-amplitude and frequency-phase plots, and reconstruct it with the IDFT
- Keep original signals unchanged while producing new processed results
- Use a dark-themed professional desktop interface

## Technology Stack

- Python 3.11+
- PySide6
- NumPy
- Matplotlib
- SciPy is not required for the core implementation
- pytest

## Installation

Open Windows PowerShell in the project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the Application

```powershell
python main.py
```

## Run the Tests

```powershell
python -m pytest -v
```

## TXT File Format

The application loads and exports signals using the following format:

```text
N
sample_index sample_value
sample_index sample_value
...
```

Example:

```text
5
-2 1.5
-1 2.0
0 3.5
1 2.0
2 1.5
```

## Discrete and Continuous Visualization

- Discrete representation uses a stem plot with markers and labels for sample indices.
- Continuous representation uses a smooth interpolated or analytic curve for generated sinusoidal signals.
- The application makes a clear distinction between sampled data and a continuous-time mathematical reconstruction.

## Sampling Theorem

For a sinusoid with frequency f, the sampling frequency must satisfy:

$F_s > 2|f|$

This framework validates that condition before generating sinusoidal signals and warns the user if the rate is insufficient.

## Implemented Operations

The application currently supports:

- Addition: $y[n] = x_1[n] + x_2[n] + \dots$
- Scalar multiplication: $y[n] = A x[n]$
- Subtraction: $y[n] = x_1[n] - x_2[n]$
- Delay: $y[n] = x[n-k]$
- Advance: $y[n] = x[n+k]$
- Folding: $y[n] = x[-n]$
- Quantization: map each sample to the midpoint of one of the requested uniform levels
- Moving Average (Task 5): $y[n] = \frac{1}{W} \sum_{k=0}^{W-1} x[n+k]$ with user-configurable window size $W$
- First Derivative / Sharpening (Task 5): $Y(n) = x(n) - x(n-1)$
- Second Derivative / Sharpening (Task 5): $Y(n) = x(n+1) - 2x(n) + x(n-1)$
- Convolution (Task 5): $y[n] = (x_1 * x_2)[n] = \sum_k x_1[k] \cdot x_2[n-k]$
- Fourier Transform: view the DFT magnitude and phase against frequency (Hz); select the generated spectrum and use IDFT to reconstruct the time-domain signal
- Test Case Verification: In-app and script-level `Compare_Signals` / `compare_signals` to validate outputs against expected benchmark test files.

The implementation uses aligned sample indices and treats missing index values as zero when combining signals.

## Task 7 — Correlation, delay and classification

The calculations are in `app/services/correlation.py`.
For each lag, keep the first signal fixed and shift the second one left.
Multiply aligned samples and add the products. For periodic signals the samples
wrap to the start. For non-periodic signals the empty positions contribute zero.

For example, the first pair in the lab is `[2, 1, 0, 0, 3]` and `[3, 2, 1, 1, 5]`.
At lag 0 the product sum is 23. At lag 1 the second signal becomes
`[2, 1, 1, 5, 3]`, giving 14. Divide by N for ordinary correlation.
For normalized correlation, divide by the square root of the product of the
two signal energies. Each energy is the sum of squared samples. Here the
divisor is sqrt(14 × 40), so the first two results are 0.971927 and 0.591608.

- **Delay** — Find the lag with the largest absolute correlation. Squaring
  the values preserves the magnitude ordering. At 100 Hz each sample takes
  0.01 seconds, so lag 5 means 0.05 seconds.
- **Classification** — Compare the test recording with each training recording
  at all circular shifts. Keep each recording's highest normalized correlation,
  average those peaks within each class, then select the larger average.
  Class 1 is Down and Class 2 is Up. The lab provides no answer key for these labels.

## Task 8 — FIR filtering

The calculations are in `app/services/fir.py`. A finite impulse response filter
uses a finite list of weights, called taps, to combine shifted copies of a signal.

1. Select the first window that meets the required stopband attenuation.

   | Maximum attenuation (dB) | Window | Length factor |
   | --- | --- | --- |
   | 21 | Rectangular | 0.9 |
   | 44 | Hann | 3.1 |
   | 53 | Hamming | 3.3 |
   | 74 | Blackman | 5.5 |

2. Compute factor × sampling rate / transition width. Round up to an odd
   length so there is a center tap and equal numbers of taps on both sides.
3. Move each edge by half the transition width, then divide by the sampling
   rate. Low pass moves up, high pass moves down, band pass expands and band stop shrinks.
4. Build a low-pass response using sin(2πfn)/(πn). At n = 0 the limit is 2f.
   An impulse is 1 at zero and 0 elsewhere. Subtract low pass from the impulse
   to obtain high pass. Subtract two low passes to keep only their intervening
   band. Subtract that band from the impulse to reject it.
5. Multiply each ideal tap by its window value to control the ripples caused
   by cutting off the infinite response.
6. Direct convolution adds each product x[i] × h[j] at output position i+j.
   The frequency method pads both lists to M+N−1 samples, multiplies matching
   DFT bins and applies the IDFT. Padding prevents the end wrapping onto the start.
   The existing DFT uses nested loops, so this version has no FFT speedup.

For case 1, 50 dB selects Hamming. The length is 3.3 × 8000 / 500 = 52.8,
so use 53 taps from −26 to 26. The adjusted cutoff is (1500 + 250) / 8000
= 0.21875, giving a center tap of 0.4375. Case 2 applies these weights to
400 ECG samples and produces 400 + 53 − 1 = 452 samples.

Run `python -m pytest -q tests/test_tasks_7_8.py` to check both labs.
The fixtures are in `tests/testcases_lab7` and `tests/testcases_lab8`.

## Project Structure

```text
DSP/
├── app/
│   ├── __init__.py
│   ├── main_window.py
│   ├── theme.py
│   ├── dialogs/
│   │   ├── __init__.py
│   │   ├── about_dialog.py
│   │   ├── operation_dialogs.py
│   │   └── signal_generation_dialog.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── signal_model.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── signal_generation.py
│   │   ├── signal_io.py
│   │   └── signal_operations.py
│   └── widgets/
│       ├── __init__.py
│       ├── signal_list_widget.py
│       └── signal_plot_widget.py
├── tests/
│   ├── testcases_lab5/
│   │   ├── Convolution testcases/
│   │   ├── Derivative testcases/
│   │   └── Moving Average testcases/
│   ├── test_signal_generation.py
│   ├── test_signal_io.py
│   ├── test_signal_operations.py
│   └── test_task5.py
├── .gitignore
├── main.py
├── README.md
├── requirements.txt
└── sitecustomize.py
```
```

## Known Limitations

- The GUI is designed for desktop use; it is not intended for mobile environments.
- Continuous visualization is approximate for loaded discrete signals because the original analog waveform is not known.
- Very large sample counts are intentionally limited to keep the interface responsive.

## Notes

This project is intentionally modular so new signal-processing tasks can be added without altering the core signal model or the GUI shell.
"# DSP" 
