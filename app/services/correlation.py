from pathlib import Path


def correlation(x, y, periodic=True, normalized=True):
    n = len(x)
    if n == 0 or len(y) != n:
        raise ValueError("Choose two nonempty signals of equal length.")

    divisor = n
    if normalized:
        energy_x = 0
        energy_y = 0
        for i in range(n):
            energy_x += x[i] * x[i]
            energy_y += y[i] * y[i]
        divisor = (energy_x * energy_y) ** 0.5
        if divisor == 0:
            raise ValueError("Cannot normalize a signal with zero energy.")

    result = []
    for lag in range(n):
        total = 0
        for i in range(n):
            j = i + lag
            if j >= n:
                if not periodic:
                    break  # The remaining samples are zeros.
                j -= n
            total += x[i] * y[j]
        result.append(total / divisor)
    return result


def time_delay(values, fs):
    if fs <= 0 or len(values) == 0:
        raise ValueError("Provide correlation values and a positive sampling frequency.")
    best = 0
    for i in range(1, len(values)):
        if values[i] ** 2 > values[best] ** 2:
            best = i
    return best, best / fs


def read_eog(path):
    samples = []
    for line in Path(path).read_text().splitlines():
        if line.strip():
            samples.append(float(line))
    return samples


def class_score(test, folder):
    total = 0
    count = 0
    for path in Path(folder).glob("*.txt"):
        values = correlation(test, read_eog(path))
        peak = values[0]
        for value in values:
            if value > peak:
                peak = value
        total += peak
        count += 1
    if count == 0:
        raise ValueError(f"No training signals in {folder}.")
    return total / count


def classify(test, down_folder, up_folder):
    down = class_score(test, down_folder)
    up = class_score(test, up_folder)
    label = "Tie"
    if down > up:
        label = "Down"
    elif up > down:
        label = "Up"
    return label, down, up
