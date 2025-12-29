# 🏰 SOVEREIGN COMMAND CENTER v2.0

> **Lord Protocol** - The Ultimate Local AI Infrastructure Control Hub

A stunning, real-time dashboard and intelligent service management system for your Sovereign AI Stack.

## ✨ Features

### 🔭 **Telemetry Aggregator**
- Real-time metrics from all services
- Redis-backed persistence
- WebSocket streaming
- Historical data analysis

### 🔧 **Auto-Recovery Daemon**
- Watches hibernated MLX processes
- Automatic restart with exponential backoff
- Resource-aware recovery
- Failure learning

### 🧠 **Model Hot-Swap Intelligence**
- Dynamic model loading/unloading
- Memory pressure-based decisions
- Tier system (minimal → lightweight → standard → heavy)
- Protected guardian model

### 💓 **Health Monitor**
- Unified heartbeat for all services
- Redis publishing
- Critical service detection

### ⚖️ **Dynamic Load Balancer**
- Adaptive strategy
- Ready for multi-instance Ollama
- Latency tracking

### 📊 **Beautiful Dashboard**
- Glassmorphism design
- Real-time updates via WebSocket
- Animated aurora background
- Service health indicators
- Model status
- Activity log

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
cd ~/STEM_SCAFFOLDING/SOVEREIGN_COMMAND_CENTER
pip install -r requirements.txt

# 2. Start Command Center
chmod +x scripts/launch.sh
./scripts/launch.sh start

# 3. Open Dashboard
open http://localhost:8888
```

---

## 📁 Structure

```
SOVEREIGN_COMMAND_CENTER/
├── config/
│   └── thresholds.yaml      # Tunable thresholds
├── dashboard/
│   ├── index.html           # Dashboard UI
│   ├── styles.css           # Glassmorphism styles
│   └── app.js               # Real-time updates
├── src/
│   ├── telemetry_aggregator.py
│   ├── auto_recovery.py
│   ├── model_hotswap.py
│   ├── health_monitor.py
│   └── load_balancer.py
├── scripts/
│   ├── launch.sh            # Service launcher
│   └── orchestrator.py      # Unified runner
├── logs/                    # Service logs
├── pids/                    # Process IDs
└── data/                    # Persistent state
```

---

## ⚙️ Configuration

Edit `config/thresholds.yaml` to tune:

| Section | Key Settings |
|---------|-------------|
| `circuit_breaker.memory` | Warning/Critical/Panic thresholds |
| `auto_recovery` | Delay, max attempts, backoff |
| `model_hotswap` | Tier thresholds, protected models |
| `telemetry` | Collection interval, retention |
| `dashboard` | Ports, refresh intervals |

---

## 🌐 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Dashboard UI |
| `GET /api/telemetry` | Latest snapshot |
| `GET /api/telemetry/history` | Historical data |
| `GET /api/services` | Service health |
| `GET /api/health` | Server health |
| `WS /ws` | Real-time stream |

---

## 🎛️ Commands

```bash
# Start all services
./scripts/launch.sh start

# Stop all services
./scripts/launch.sh stop

# Restart
./scripts/launch.sh restart

# Check status
./scripts/launch.sh status
```

---

## 🔗 Integration

The Command Center integrates with:

- **Circuit Breaker** - Reads state from logs
- **Ollama** - Model management
- **Redis** - Telemetry persistence
- **Guardian Service** - Health checks
- **Homarr** - Can be added as tile

---

## 📈 Future Enhancements

- [ ] Prometheus metrics export
- [ ] Grafana dashboards
- [ ] Mobile app support
- [ ] Multi-node orchestration
- [ ] ML-based anomaly detection

---

## 🏗️ Built With

- **Python 3.14** - Async everything
- **aiohttp** - HTTP/WebSocket server
- **Redis** - Fast persistence
- **Glassmorphism CSS** - Beautiful UI

---

*Lord Protocol v2.0 - December 2025*
