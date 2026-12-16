"""Windowed spectral estimator for synthetic rotating-equipment vibration."""
import numpy as np

MIN_HZ = 5.0
MAX_HZ = 100.0
CONFIDENCE_MIN = 8.0

def generate(fundamental_hz, a1=1.0, a2=0.25, noise=0.05, seed=1,
             sample_rate_hz=1000.0, count=4096):
    if not MIN_HZ <= fundamental_hz <= MAX_HZ:
        raise ValueError("fundamental outside supported range")
    rng = np.random.default_rng(seed)
    time = np.arange(count) / sample_rate_hz
    return (a1 * np.sin(2 * np.pi * fundamental_hz * time + 0.2)
            + a2 * np.sin(2 * np.pi * 2 * fundamental_hz * time + 1.1)
            + noise * rng.normal(size=count))

def estimate(samples, sample_rate_hz):
    data = np.asarray(samples, dtype=float)
    if sample_rate_hz <= 0 or len(data) < 256:
        raise ValueError("positive sample rate and at least 256 samples required")
    if not np.all(np.isfinite(data)):
        raise ValueError("samples must be finite")
    windowed = (data - np.mean(data)) * np.hanning(len(data))
    magnitude = np.abs(np.fft.rfft(windowed))
    low = int(np.ceil(MIN_HZ * len(data) / sample_rate_hz))
    high = int(np.floor(MAX_HZ * len(data) / sample_rate_hz))
    if low < 1 or 3 * high + 1 >= len(magnitude):
        raise ValueError("sample rate does not preserve the harmonic search range")

    def local_peak(index):
        return float(np.max(magnitude[index - 1:index + 2]))

    scores = []
    for index in range(low, high + 1):
        scores.append(magnitude[index] + 0.5 * local_peak(2 * index)
                      + 0.25 * local_peak(3 * index))
    peak = low + int(np.argmax(scores))
    median = float(np.median(magnitude[low:high + 1]))
    confidence = float(magnitude[peak] / max(median, 1e-30))
    if confidence < CONFIDENCE_MIN:
        raise ValueError("no confident rotating component")

    left, center, right = magnitude[peak - 1:peak + 2]
    denominator = left - 2 * center + right
    offset = 0.0 if denominator == 0 else 0.5 * (left - right) / denominator
    frequency = (peak + offset) * sample_rate_hz / len(data)
    return {"frequency_hz": float(frequency),
            "rpm": float(frequency * 60), "confidence": confidence,
            "bin_width_hz": sample_rate_hz / len(data)}
