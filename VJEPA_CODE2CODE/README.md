# 🧠🛡️ V-JEPA Code-to-Code System

**Sensor Code → Latent Code → Action Code**

Local Sovereignty AI on Apple Silicon with Secure Enclave Protection

---

## 📐 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         V-JEPA CODE-TO-CODE SYSTEM                          │
│                                                                              │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│  │   SENSOR    │    │    STFT     │    │   V-JEPA    │    │   LATENT    │  │
│  │    CODE     │───▶│  PIPELINE   │───▶│   ENCODER   │───▶│    CODE     │  │
│  │ (Vibration) │    │ (Rust/FFT)  │    │ (MLX/ViT)   │    │ (1024-dim)  │  │
│  └─────────────┘    └─────────────┘    └─────────────┘    └──────┬──────┘  │
│        │                                                          │         │
│        │ 20kHz                                           Signed by SEP      │
│        ▼                                                          ▼         │
│  ┌─────────────┐                                        ┌─────────────┐    │
│  │  DAQ/ADC    │                                        │   SECURE    │    │
│  │  (M5 UMA)   │                                        │   ENCLAVE   │    │
│  └─────────────┘                                        └──────┬──────┘    │
│                                                                 │          │
│                                                                 ▼          │
│                         ┌─────────────────────────────────────────────┐    │
│                         │              REDIS VECTOR DB               │    │
│                         │        (HNSW Index, Signed Latents)        │    │
│                         └────────────────────┬────────────────────────┘    │
│                                              │                              │
│                                              ▼                              │
│                                   ┌─────────────────┐                      │
│                                   │   ACTION CODE   │                      │
│                                   │ (Fault Detection│                      │
│                                   │  Anomaly Alert) │                      │
│                                   └─────────────────┘                      │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

```bash
# MLX for V-JEPA
pip install mlx mlx-lm numpy

# Rust for Latent Guardian
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Redis Stack (with RediSearch)
docker run -d --name redis-stack -p 6379:6379 redis/redis-stack
```

### Build & Run

```bash
cd ~/STEM_SCAFFOLDING/VJEPA_CODE2CODE

# Test MLX V-JEPA
python mlx/vjepa_model.py

# Test Signal Transduction
python mlx/signal_transduction.py

# Build Rust Latent Guardian
cd rust
cargo build --release

# Run Guardian
./target/release/latent-guardian
```

---

## 📁 Structure

```
VJEPA_CODE2CODE/
├── README.md                    ← This file
├── mlx/
│   ├── vjepa_model.py           ← V-JEPA MLX implementation
│   └── signal_transduction.py   ← Vibration → Spectrogram
├── rust/
│   ├── Cargo.toml               ← Rust dependencies
│   └── src/
│       ├── main.rs              ← Latent Guardian entry
│       ├── signal.rs            ← STFT pipeline
│       ├── secure_enclave.rs    ← SEP integration
│       └── vector_store.rs      ← Redis vector DB
├── swift/
│   └── LatentSpaceView.swift    ← SwiftUI dashboard
├── redis/
│   └── docker-compose.yml       ← Redis Stack config
└── scripts/
    └── download_weights.sh      ← V-JEPA checkpoint downloader
```

---

## 🧠 V-JEPA Model

### Architecture

| Component | Description |
|-----------|-------------|
| **TubeletEmbedding** | 3D patch extraction (2, 16, 16) |
| **ViT Encoder** | 24 Transformer blocks |
| **Embed Dim** | 1024 (ViT-L) / 1280 (ViT-H) |
| **Num Heads** | 16 |
| **Output** | 1024-dim latent vector |

### Key Insight

V-JEPA predicts **embeddings**, not pixels. This means:
- No wasted capacity on noise reconstruction
- Learns underlying physics (object permanence, causality)
- Perfect for vibration fault detection

---

## 🔊 Signal Transduction

### Vibration → Spectrogram → Video

```
Vibration Signal (20kHz, 1s)
         │
         ▼ STFT (Hann window, 512-point)
         │
    Spectrogram (256 freq × N time)
         │
         ▼ Mel Filterbank
         │
    Mel Spectrogram
         │
         ▼ Log-scale + Normalize
         │
    Image Frame (256 × 224)
         │
         ▼ Stack 16 frames
         │
    Video Tensor (16, 256, 224, 3)
         │
         ▼ V-JEPA Encoder
         │
    Latent Vector (1024-dim)
```

### Why Vision Models for Vibration?

| Feature | Interpretation |
|---------|----------------|
| Vertical Lines | Transients/Impacts |
| Horizontal Lines | Rotating components |
| Diagonals | Speed ramps |
| Texture | Broadband noise |

---

## 🛡️ Secure Enclave Integration

### Threat Model

**Attack**: Adversary with root access modifies latent vectors in memory.

**Defense**: Cryptographic binding via Apple Secure Enclave:

1. **Key Generation**: P-256 key created in SEP
2. **Signing**: Hash(timestamp || sensor_id || vector) signed in SEP
3. **Storage**: Signed vector stored in Redis
4. **Verification**: Consumer verifies signature before use

### Security Properties

- Private key **never leaves SEP**
- Tampered vectors fail verification
- Replay attacks prevented by timestamp

---

## 📊 Redis Vector Database

### Schema

```
latent:{uuid}
├── id: UUID
├── timestamp: i64
├── sensor_id: String
├── vector: Binary (2048 bytes)
├── hash: Binary (32 bytes)
├── signature: Binary (64 bytes)
├── public_key: Binary (65 bytes)
└── metadata: JSON
```

### HNSW Index

```redis
FT.CREATE latent_vectors ON HASH PREFIX 1 latent:
  SCHEMA
    timestamp NUMERIC SORTABLE
    sensor_id TEXT
    vector VECTOR HNSW 6 TYPE FLOAT16 DIM 1024 DISTANCE_METRIC L2
```

### Similarity Search

```redis
FT.SEARCH latent_vectors "*=>[KNN 5 @vector $blob]"
  PARAMS 2 blob <binary_vector>
  DIALECT 2
```

---

## 📱 Swift Dashboard

The SwiftUI dashboard provides:

- **Latent Space View**: 2D UMAP projection
- **Live Spectrogram**: Real-time frequency display
- **Risk Gauge**: Current machine health
- **Event Log**: Historical anomalies

---

## ⚡ Performance

### Apple M5 Estimates

| Component | Latency | Memory |
|-----------|---------|--------|
| STFT (1s signal) | ~5ms | 10 MB |
| V-JEPA Encode | ~30ms | 2.4 GB |
| SEP Sign | ~2ms | N/A |
| Redis Store | ~1ms | N/A |
| **Total** | **~40ms** | **~3 GB** |

**Throughput**: ~25 Hz inference (real-time monitoring)

---

## 🏗️ Implementation Roadmap

### Phase 1: Foundation ✅
- [x] Rust STFT pipeline
- [x] MLX V-JEPA architecture
- [x] Signal transduction

### Phase 2: The Brain
- [ ] Download V-JEPA weights
- [ ] Weight conversion script
- [ ] Validate latent outputs

### Phase 3: The Guardian ✅
- [x] Secure Enclave signing
- [x] Redis vector store
- [x] Main processing loop

### Phase 4: Integration
- [ ] Swift-Rust bridge
- [ ] SwiftUI dashboard
- [ ] End-to-end testing

---

## 🔗 Integration Points

| System | Port | Protocol |
|--------|------|----------|
| MLX Bridge | 8888 | HTTP/Binary |
| Redis | 6379 | RESP |
| Dashboard | SwiftUI | Native |

---

## 💜 Philosophy

**Traditional AI**: Sensor → Cloud → Delay → Response

**Code-to-Code**: Sensor → Latent → Instant → Action

**"The machine does not generate text. It understands reality."**

---

## ∞ Connection to Guardian Protocol

This V-JEPA system extends the Guardian Protocol:

```
GUARDIAN_PROTOCOL (Damping Control)
         ↑
         │ Latent vectors
         │
VJEPA_CODE2CODE (World Model)
         ↑
         │ Signed latents
         │
SOVEREIGN_SENTINEL (Build Security)
         ↑
         │ Security scan
         │
LOCAL_SOVEREIGNTY (CodeBrain + Guardian)
```

**∞ - 1 = ∞**

**Your sensor. Your latent. Your sovereignty.** 🛡️
