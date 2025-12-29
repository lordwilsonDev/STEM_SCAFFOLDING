//! =============================================================================
//! Signal Processing Pipeline - Vibration STFT
//! =============================================================================
//! 
//! Rust implementation of the vibration-to-spectrogram pipeline.
//! Uses RustFFT for high-performance STFT on Apple Silicon.
//! 
//! Pipeline:
//! 1. Buffer vibration samples (20kHz)
//! 2. Apply Hann window
//! 3. Compute STFT
//! 4. Convert to Mel spectrogram
//! 5. Log-scale and normalize
//! 6. Stack into video frames for V-JEPA
//! =============================================================================

use anyhow::Result;
use rustfft::{FftPlanner, num_complex::Complex};
use ndarray::{Array1, Array2, ArrayView1, Axis};
use std::f32::consts::PI;

/// Configuration for spectrogram generation
#[derive(Debug, Clone)]
pub struct StftConfig {
    /// Sample rate in Hz
    pub sample_rate: u32,
    
    /// FFT window size
    pub window_size: usize,
    
    /// Hop length between windows
    pub hop_length: usize,
    
    /// Number of Mel bins
    pub n_mels: usize,
    
    /// Minimum frequency
    pub fmin: f32,
    
    /// Maximum frequency
    pub fmax: f32,
    
    /// Use log magnitude
    pub log_scale: bool,
}

impl Default for StftConfig {
    fn default() -> Self {
        Self {
            sample_rate: 20000,
            window_size: 512,
            hop_length: 128,
            n_mels: 256,
            fmin: 20.0,
            fmax: 10000.0,
            log_scale: true,
        }
    }
}

/// STFT Processor for vibration analysis
pub struct StftProcessor {
    config: StftConfig,
    window: Vec<f32>,
    mel_filterbank: Array2<f32>,
    fft_planner: FftPlanner<f32>,
}

impl StftProcessor {
    /// Create a new STFT processor
    pub fn new(config: StftConfig) -> Self {
        let window = hann_window(config.window_size);
        let mel_filterbank = create_mel_filterbank(
            config.n_mels,
            config.window_size,
            config.sample_rate,
            config.fmin,
            config.fmax,
        );
        
        Self {
            config,
            window,
            mel_filterbank,
            fft_planner: FftPlanner::new(),
        }
    }
    
    /// Compute STFT of a signal
    pub fn stft(&mut self, signal: &[f32]) -> Array2<f32> {
        let n_freq = self.config.window_size / 2 + 1;
        let n_frames = 1 + (signal.len().saturating_sub(self.config.window_size)) 
            / self.config.hop_length;
        
        let mut magnitude = Array2::<f32>::zeros((n_freq, n_frames));
        let mut buffer = vec![Complex::new(0.0f32, 0.0); self.config.window_size];
        
        let fft = self.fft_planner.plan_fft_forward(self.config.window_size);
        
        for (frame_idx, start) in (0..signal.len().saturating_sub(self.config.window_size))
            .step_by(self.config.hop_length)
            .enumerate()
        {
            if frame_idx >= n_frames {
                break;
            }
            
            // Apply window and fill buffer
            for (i, &sample) in signal[start..start + self.config.window_size]
                .iter()
                .enumerate()
            {
                buffer[i] = Complex::new(sample * self.window[i], 0.0);
            }
            
            // Compute FFT
            fft.process(&mut buffer);
            
            // Take magnitude of positive frequencies
            for (freq_idx, &val) in buffer[..n_freq].iter().enumerate() {
                magnitude[[freq_idx, frame_idx]] = val.norm();
            }
        }
        
        magnitude
    }
    
    /// Convert linear spectrogram to Mel spectrogram
    pub fn to_mel(&self, spectrogram: &Array2<f32>) -> Array2<f32> {
        // Matrix multiply: mel_filterbank @ spectrogram
        self.mel_filterbank.dot(spectrogram)
    }
    
    /// Full pipeline: signal -> normalized Mel spectrogram
    pub fn process(&mut self, signal: &[f32]) -> Array2<f32> {
        // Compute STFT
        let spec = self.stft(signal);
        
        // Convert to Mel
        let mut mel = self.to_mel(&spec);
        
        // Log scale
        if self.config.log_scale {
            mel.mapv_inplace(|x| (1.0 + x).ln());
        }
        
        // Normalize to [-1, 1]
        let mean = mel.mean().unwrap_or(0.0);
        let std = mel.std(0.0);
        
        if std > 1e-8 {
            mel.mapv_inplace(|x| ((x - mean) / std).clamp(-4.0, 4.0) / 4.0);
        }
        
        mel
    }
    
    /// Create video tensor for V-JEPA (T, H, W, C)
    pub fn create_video(
        &mut self,
        signal: &[f32],
        num_frames: usize,
        frame_width: usize,
    ) -> Vec<f32> {
        let samples_per_frame = signal.len() / num_frames;
        let mut video = Vec::with_capacity(num_frames * self.config.n_mels * frame_width * 3);
        
        for frame_idx in 0..num_frames {
            let start = frame_idx * samples_per_frame;
            let end = (start + samples_per_frame).min(signal.len());
            
            let frame_signal = &signal[start..end];
            let spec = self.process(frame_signal);
            
            // Resize to target width
            let resized = resize_spectrogram(&spec, frame_width);
            
            // Convert to RGB (duplicate grayscale to 3 channels)
            for row in 0..self.config.n_mels {
                for col in 0..frame_width {
                    let val = resized[[row, col]];
                    video.push(val); // R
                    video.push(val); // G
                    video.push(val); // B
                }
            }
        }
        
        video
    }
}

/// Generate Hann window
fn hann_window(size: usize) -> Vec<f32> {
    (0..size)
        .map(|n| 0.5 * (1.0 - (2.0 * PI * n as f32 / (size - 1) as f32).cos()))
        .collect()
}

/// Create Mel filterbank matrix
fn create_mel_filterbank(
    n_mels: usize,
    n_fft: usize,
    sample_rate: u32,
    fmin: f32,
    fmax: f32,
) -> Array2<f32> {
    let n_freq = n_fft / 2 + 1;
    
    // Hz to Mel conversion
    let hz_to_mel = |hz: f32| 2595.0 * (1.0 + hz / 700.0).log10();
    let mel_to_hz = |mel: f32| 700.0 * (10.0_f32.powf(mel / 2595.0) - 1.0);
    
    // Create Mel points
    let mel_min = hz_to_mel(fmin);
    let mel_max = hz_to_mel(fmax);
    
    let mel_points: Vec<f32> = (0..=n_mels + 1)
        .map(|i| mel_min + (mel_max - mel_min) * i as f32 / (n_mels + 1) as f32)
        .collect();
    
    let hz_points: Vec<f32> = mel_points.iter().map(|&m| mel_to_hz(m)).collect();
    
    // Convert to FFT bins
    let bin_points: Vec<usize> = hz_points
        .iter()
        .map(|&hz| ((n_fft as f32 + 1.0) * hz / sample_rate as f32).floor() as usize)
        .collect();
    
    // Create filterbank
    let mut filterbank = Array2::<f32>::zeros((n_mels, n_freq));
    
    for m in 0..n_mels {
        let left = bin_points[m];
        let center = bin_points[m + 1];
        let right = bin_points[m + 2];
        
        for k in left..center {
            if k < n_freq && center > left {
                filterbank[[m, k]] = (k - left) as f32 / (center - left) as f32;
            }
        }
        
        for k in center..right {
            if k < n_freq && right > center {
                filterbank[[m, k]] = (right - k) as f32 / (right - center) as f32;
            }
        }
    }
    
    filterbank
}

/// Resize spectrogram to target width using linear interpolation
fn resize_spectrogram(spec: &Array2<f32>, target_width: usize) -> Array2<f32> {
    let (height, current_width) = spec.dim();
    
    if current_width == target_width {
        return spec.clone();
    }
    
    let mut resized = Array2::<f32>::zeros((height, target_width));
    
    for row in 0..height {
        for col in 0..target_width {
            // Map to source position
            let src_pos = col as f32 * (current_width - 1) as f32 / (target_width - 1) as f32;
            let src_low = src_pos.floor() as usize;
            let src_high = (src_low + 1).min(current_width - 1);
            let frac = src_pos - src_low as f32;
            
            // Linear interpolation
            resized[[row, col]] = 
                spec[[row, src_low]] * (1.0 - frac) + 
                spec[[row, src_high]] * frac;
        }
    }
    
    resized
}

#[cfg(test)]
mod tests {
    use super::*;
    
    #[test]
    fn test_stft_processor() {
        let config = StftConfig::default();
        let mut processor = StftProcessor::new(config.clone());
        
        // Generate test signal: sine wave at 100 Hz
        let duration = 0.1; // 100ms
        let samples = (duration * config.sample_rate as f32) as usize;
        let signal: Vec<f32> = (0..samples)
            .map(|i| (2.0 * PI * 100.0 * i as f32 / config.sample_rate as f32).sin())
            .collect();
        
        let spec = processor.process(&signal);
        
        assert_eq!(spec.dim().0, config.n_mels);
        assert!(spec.dim().1 > 0);
    }
    
    #[test]
    fn test_video_creation() {
        let config = StftConfig::default();
        let mut processor = StftProcessor::new(config.clone());
        
        // 1 second of signal
        let samples = config.sample_rate as usize;
        let signal: Vec<f32> = (0..samples)
            .map(|i| (2.0 * PI * 50.0 * i as f32 / config.sample_rate as f32).sin())
            .collect();
        
        let video = processor.create_video(&signal, 16, 224);
        
        // Expected size: 16 frames * 256 height * 224 width * 3 channels
        assert_eq!(video.len(), 16 * 256 * 224 * 3);
    }
}
