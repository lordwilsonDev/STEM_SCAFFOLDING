"""
Vibration-to-Spectrogram Signal Transduction
=============================================
Converts raw vibration sensor data into spectrogram "video" for V-JEPA

The Physics:
- Vibration signal x(t) at 20-50kHz sampling
- STFT transforms to S(t, f) = |STFT(x)|²
- Log-magnitude scaling for dynamic range
- Normalization to V-JEPA input range [-1, 1]

Output: (B, T, H, W, C) tensor where:
- T = temporal frames (16 for V-JEPA)
- H = frequency bins (256 standard)
- W = time windows per frame
- C = channels (1 for mono, 3 for tri-axial)
"""

import numpy as np
from typing import Tuple, Optional, List
from dataclasses import dataclass
import json


@dataclass
class SpectrogramConfig:
    """Configuration for spectrogram generation."""
    sample_rate: int = 20000        # Hz
    window_size: int = 512          # FFT window
    hop_length: int = 128           # Stride between windows
    n_mels: int = 256               # Frequency bins
    fmin: float = 20.0              # Min frequency
    fmax: float = 10000.0           # Max frequency
    num_frames: int = 16            # V-JEPA temporal frames
    frame_width: int = 224          # Pixels per frame (V-JEPA input)
    log_scale: bool = True          # Use log magnitude
    normalize: bool = True          # Normalize to [-1, 1]


def hann_window(size: int) -> np.ndarray:
    """Generate a Hann window for STFT."""
    n = np.arange(size)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (size - 1)))


def stft(
    signal: np.ndarray,
    window_size: int = 512,
    hop_length: int = 128,
    window: Optional[np.ndarray] = None,
) -> np.ndarray:
    """
    Short-Time Fourier Transform.
    
    Args:
        signal: 1D time-domain signal
        window_size: FFT window size
        hop_length: Hop between windows
        window: Window function (Hann by default)
    
    Returns:
        Complex STFT matrix (n_freq, n_time)
    """
    if window is None:
        window = hann_window(window_size)
    
    # Pad signal to ensure we have enough samples
    pad_length = window_size // 2
    signal = np.pad(signal, (pad_length, pad_length), mode='reflect')
    
    # Calculate number of frames
    n_frames = 1 + (len(signal) - window_size) // hop_length
    
    # Allocate output
    n_freq = window_size // 2 + 1
    stft_matrix = np.zeros((n_freq, n_frames), dtype=np.complex64)
    
    for i in range(n_frames):
        start = i * hop_length
        frame = signal[start:start + window_size] * window
        stft_matrix[:, i] = np.fft.rfft(frame)
    
    return stft_matrix


def mel_filterbank(
    n_mels: int,
    n_fft: int,
    sample_rate: int,
    fmin: float = 0.0,
    fmax: Optional[float] = None,
) -> np.ndarray:
    """
    Create Mel filterbank matrix.
    
    Converts linear frequency spectrogram to Mel scale (perceptually uniform).
    """
    if fmax is None:
        fmax = sample_rate / 2
    
    # Mel scale conversion
    def hz_to_mel(hz):
        return 2595.0 * np.log10(1.0 + hz / 700.0)
    
    def mel_to_hz(mel):
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)
    
    # Create mel points
    mel_min = hz_to_mel(fmin)
    mel_max = hz_to_mel(fmax)
    mel_points = np.linspace(mel_min, mel_max, n_mels + 2)
    hz_points = mel_to_hz(mel_points)
    
    # Convert to FFT bins
    n_freq = n_fft // 2 + 1
    bin_points = np.floor((n_fft + 1) * hz_points / sample_rate).astype(int)
    
    # Create filterbank
    filterbank = np.zeros((n_mels, n_freq))
    
    for m in range(n_mels):
        left = bin_points[m]
        center = bin_points[m + 1]
        right = bin_points[m + 2]
        
        for k in range(left, center):
            filterbank[m, k] = (k - left) / (center - left)
        for k in range(center, right):
            filterbank[m, k] = (right - k) / (right - center)
    
    return filterbank


def vibration_to_spectrogram(
    signal: np.ndarray,
    config: SpectrogramConfig,
) -> np.ndarray:
    """
    Convert vibration signal to spectrogram frame.
    
    Args:
        signal: 1D vibration signal (time-domain)
        config: Spectrogram configuration
    
    Returns:
        Spectrogram image (H, W) where H=n_mels, W=time
    """
    # Compute STFT
    S = stft(signal, config.window_size, config.hop_length)
    
    # Magnitude
    magnitude = np.abs(S)
    
    # Apply Mel filterbank
    mel_fb = mel_filterbank(
        config.n_mels,
        config.window_size,
        config.sample_rate,
        config.fmin,
        config.fmax,
    )
    mel_spec = mel_fb @ magnitude
    
    # Log scale
    if config.log_scale:
        mel_spec = np.log(1.0 + mel_spec)
    
    # Normalize
    if config.normalize:
        mel_spec = (mel_spec - mel_spec.mean()) / (mel_spec.std() + 1e-8)
        mel_spec = np.clip(mel_spec / 4.0, -1.0, 1.0)  # Scale to [-1, 1]
    
    return mel_spec


def create_spectrogram_video(
    signal: np.ndarray,
    config: SpectrogramConfig,
) -> np.ndarray:
    """
    Convert continuous vibration signal to V-JEPA video tensor.
    
    Produces a stack of spectrogram frames suitable for V-JEPA input.
    
    Args:
        signal: Long vibration signal
        config: Spectrogram configuration
    
    Returns:
        Video tensor (T, H, W, C) ready for V-JEPA
    """
    # Calculate samples per frame
    samples_per_frame = len(signal) // config.num_frames
    
    frames = []
    
    for i in range(config.num_frames):
        start = i * samples_per_frame
        end = start + samples_per_frame
        frame_signal = signal[start:end]
        
        # Generate spectrogram for this segment
        spec = vibration_to_spectrogram(frame_signal, config)
        
        # Resize to target dimensions (H=n_mels, W=frame_width)
        # Use simple interpolation
        target_width = config.frame_width
        current_width = spec.shape[1]
        
        if current_width != target_width:
            # Linear interpolation
            x_old = np.linspace(0, 1, current_width)
            x_new = np.linspace(0, 1, target_width)
            spec_resized = np.zeros((config.n_mels, target_width))
            for row in range(config.n_mels):
                spec_resized[row] = np.interp(x_new, x_old, spec[row])
            spec = spec_resized
        
        # Ensure correct height
        if spec.shape[0] != config.n_mels:
            spec = spec[:config.n_mels, :]
        
        frames.append(spec)
    
    # Stack frames
    video = np.stack(frames, axis=0)  # (T, H, W)
    
    # Add channel dimension (grayscale -> 3 channels for V-JEPA)
    video = np.stack([video, video, video], axis=-1)  # (T, H, W, 3)
    
    return video.astype(np.float32)


def create_triaxial_video(
    signal_x: np.ndarray,
    signal_y: np.ndarray,
    signal_z: np.ndarray,
    config: SpectrogramConfig,
) -> np.ndarray:
    """
    Create RGB video from tri-axial vibration sensor.
    
    R = X-axis spectrogram
    G = Y-axis spectrogram
    B = Z-axis spectrogram
    
    This preserves cross-correlation information between axes.
    """
    samples_per_frame = len(signal_x) // config.num_frames
    
    frames_r = []
    frames_g = []
    frames_b = []
    
    for i in range(config.num_frames):
        start = i * samples_per_frame
        end = start + samples_per_frame
        
        spec_x = vibration_to_spectrogram(signal_x[start:end], config)
        spec_y = vibration_to_spectrogram(signal_y[start:end], config)
        spec_z = vibration_to_spectrogram(signal_z[start:end], config)
        
        # Resize if needed (same logic as above)
        target_width = config.frame_width
        
        def resize(spec):
            if spec.shape[1] != target_width:
                x_old = np.linspace(0, 1, spec.shape[1])
                x_new = np.linspace(0, 1, target_width)
                resized = np.zeros((config.n_mels, target_width))
                for row in range(config.n_mels):
                    resized[row] = np.interp(x_new, x_old, spec[row])
                return resized
            return spec[:config.n_mels, :]
        
        frames_r.append(resize(spec_x))
        frames_g.append(resize(spec_y))
        frames_b.append(resize(spec_z))
    
    # Stack into (T, H, W, 3)
    video = np.stack([
        np.stack(frames_r, axis=0),
        np.stack(frames_g, axis=0),
        np.stack(frames_b, axis=0),
    ], axis=-1)
    
    return video.astype(np.float32)


# =============================================================================
# Fault Simulation for Testing
# =============================================================================

def simulate_bearing_fault(
    duration: float = 1.0,
    sample_rate: int = 20000,
    shaft_freq: float = 30.0,  # Hz (1800 RPM)
    bpfo: float = 5.4,  # Ball Pass Frequency Outer (multiple of shaft)
    fault_severity: float = 0.3,
) -> np.ndarray:
    """
    Simulate bearing fault vibration signal.
    
    BPFO = Ball Pass Frequency Outer race defect.
    The defect creates impacts at bpfo * shaft_freq Hz.
    """
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Base rotation (shaft unbalance)
    signal = 0.5 * np.sin(2 * np.pi * shaft_freq * t)
    
    # Add harmonics
    signal += 0.2 * np.sin(2 * np.pi * 2 * shaft_freq * t)
    signal += 0.1 * np.sin(2 * np.pi * 3 * shaft_freq * t)
    
    # Add bearing fault (impacts)
    impact_freq = bpfo * shaft_freq
    impacts = fault_severity * np.abs(np.sin(2 * np.pi * impact_freq * t)) ** 20
    
    # Modulate impacts with high frequency resonance
    resonance = np.sin(2 * np.pi * 2500 * t)  # Bearing resonance ~2.5kHz
    fault_signal = impacts * resonance
    
    signal += fault_signal
    
    # Add some noise
    signal += 0.05 * np.random.randn(len(t))
    
    return signal.astype(np.float32)


def simulate_healthy_machine(
    duration: float = 1.0,
    sample_rate: int = 20000,
    shaft_freq: float = 30.0,
) -> np.ndarray:
    """Simulate healthy machine vibration (baseline)."""
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Clean rotation harmonics
    signal = 0.5 * np.sin(2 * np.pi * shaft_freq * t)
    signal += 0.1 * np.sin(2 * np.pi * 2 * shaft_freq * t)
    signal += 0.03 * np.sin(2 * np.pi * 3 * shaft_freq * t)
    
    # Light noise
    signal += 0.02 * np.random.randn(len(t))
    
    return signal.astype(np.float32)


# =============================================================================
# Test
# =============================================================================

if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  Vibration-to-Spectrogram Signal Transduction                ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print()
    
    config = SpectrogramConfig()
    
    # Simulate healthy and faulty signals
    print("Simulating vibration signals...")
    healthy_signal = simulate_healthy_machine(duration=1.0)
    faulty_signal = simulate_bearing_fault(duration=1.0, fault_severity=0.5)
    
    print(f"Signal length: {len(healthy_signal)} samples")
    print(f"Sample rate: {config.sample_rate} Hz")
    print(f"Duration: {len(healthy_signal) / config.sample_rate:.2f} seconds")
    print()
    
    # Create spectrogram videos
    print("Creating spectrogram videos for V-JEPA...")
    healthy_video = create_spectrogram_video(healthy_signal, config)
    faulty_video = create_spectrogram_video(faulty_signal, config)
    
    print(f"Video shape: {healthy_video.shape}")
    print(f"  T (frames): {healthy_video.shape[0]}")
    print(f"  H (freq bins): {healthy_video.shape[1]}")
    print(f"  W (time): {healthy_video.shape[2]}")
    print(f"  C (channels): {healthy_video.shape[3]}")
    print()
    
    # Stats
    print(f"Healthy video stats: min={healthy_video.min():.3f}, max={healthy_video.max():.3f}")
    print(f"Faulty video stats:  min={faulty_video.min():.3f}, max={faulty_video.max():.3f}")
    print()
    print("✅ Signal transduction pipeline ready!")
