# Guardian Protocol VSCode Extension

🛡️ Industrial Harmonic Preservation with V-JEPA Semantic Control

## Features

- **V-JEPA Dashboard** - Real-time Liquid Glass visualization
- **Causal Chain Tree** - Event timeline with Red/Blue confidence dots
- **Oracle Verdicts** - Safety validation history
- **Sensor Editor** - Visual editor for .sensor files
- **Damping Control** - Manual damping with MAX_DELTA_HZ safety

## Installation

```bash
cd guardian-vscode
npm install
npm run compile
```

Then press F5 to launch Extension Development Host.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `guardian.serverUrl` | `http://127.0.0.1:8080` | Guardian Server URL |
| `guardian.vjepaUrl` | `http://127.0.0.1:8765` | V-JEPA Bridge URL |
| `guardian.maxDeltaHz` | `10` | Maximum frequency delta |
| `guardian.confidenceThreshold` | `0.85` | Blue threshold |
| `guardian.autoStart` | `false` | Auto-start server |
| `guardian.pollingInterval` | `100` | Dashboard update (ms) |

## Commands

- `Guardian: Start Guardian Server`
- `Guardian: Stop Guardian Server`
- `Guardian: Show V-JEPA Dashboard`
- `Guardian: Apply Manual Damping`
- `Guardian: Run Performance Benchmark`

## Usage

1. Start the Guardian Server: `Cmd+Shift+P` → "Guardian: Start Guardian Server"
2. Open the Guardian sidebar (shield icon)
3. View real-time damping stats and causal chain
4. Create `.sensor` files for visual sensor data editing

## Development

```bash
npm run watch    # Watch mode
npm run compile  # Build once
npm run package  # Create .vsix
```

## Architecture

```
Extension Host
     │
     ├─► HTTP Client ─────► Guardian Server (Rust, :8080)
     │                            │
     │                            ├─► V-JEPA Bridge (Python, :8765)
     │                            │
     │                            └─► Redis (Motia, :6379)
     │
     ├─► Webview Dashboard ─► Real-time Charts
     │
     ├─► Tree Views ─────────► Causal Chain, Verdicts
     │
     └─► Custom Editor ──────► .sensor file editing
```

## License

MIT - Lord Protocol
