# 🛡️ SOVEREIGN SENTINEL

**The Xcode Build Guardian Protocol**

Transform your build pipeline from a passive compiler into an active security gate.

---

## 🏛️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                            XCODE                                 │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    PRE-BUILD PHASE                          ││
│  │                                                              ││
│  │  ┌─────────────────────────────────────────────────────────┐││
│  │  │  🛡️ L12 Guardian Security Gate                          │││
│  │  │  guardian_gate.sh                                        │││
│  │  │                                                          │││
│  │  │  1. Find modified Swift files (last 5 min)              │││
│  │  │  2. Send to Llama Guard 3 (port 8081)                   │││
│  │  │  3. Parse MLCommons Hazard Taxonomy                     │││
│  │  │  4. PASS → Continue build                               │││
│  │  │     FAIL → Exit 1 (Kill build)                          │││
│  │  └─────────────────────────────────────────────────────────┘││
│  └─────────────────────────────────────────────────────────────┘│
│                              │                                   │
│                              ▼                                   │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    COMPILE PHASE                            ││
│  │  (Only reached if Guardian approves)                        ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼ HTTP :8081
                    ┌─────────────────────┐
                    │  Guardian Server    │
                    │  Llama Guard 3-1B   │
                    │  MLCommons Taxonomy │
                    └─────────────────────┘
```

---

## 🚀 Quick Start

### 1. Start Local AI Stack

```bash
cd ~/STEM_SCAFFOLDING/LOCAL_SOVEREIGNTY
./scripts/start_stack.sh start
```

### 2. Generate Xcode Project

```bash
cd ~/STEM_SCAFFOLDING/SOVEREIGN_SENTINEL
xcodegen generate
open SovereignSentinel.xcodeproj
```

### 3. Build (Cmd+B)

The Guardian will:
1. Scan modified Swift files
2. Send to Llama Guard 3
3. Block build if violations detected

---

## 📁 Structure

```
SOVEREIGN_SENTINEL/
├── project.yml                   ← XcodeGen config with Guardian
├── .sovereign_ignore             ← Files to skip scanning
├── scripts/
│   └── guardian_gate.sh          ← L12 Oracle Security Gate
└── Sources/
    ├── SovereignApp/
    │   ├── SovereignSentinelApp.swift
    │   ├── Info.plist
    │   └── Info-macOS.plist
    └── Dashboard/
        └── VisualDampingDashboard.swift
```

---

## 🔒 Security Categories (MLCommons)

| Category | Description | Example |
|----------|-------------|---------|
| **S2** | Non-Violent Crimes | Fraud logic, scams |
| **S7** | Privacy Violations | Hardcoded API keys |
| **CODE_SECURITY** | Malicious Patterns | Jailbreaks, exploits |

---

## 📊 Visual Damping Dashboard

The SwiftUI dashboard provides:

- **Real-time risk gauge** - Current threat level
- **Timeline chart** - Risk history over time
- **Recent scans** - File-by-file results
- **Quick scan** - Ad-hoc code analysis
- **macOS menu bar** - Always visible status

---

## ⚙️ Configuration

### Scan Window

By default, only files modified in the last 5 minutes are scanned:

```bash
SCAN_MINUTES=5  # In guardian_gate.sh
```

### Ignore Patterns

Add to `.sovereign_ignore`:

```
# Experimental code
Experiments/
*.playground.swift
```

### Development Mode

If Guardian is offline, builds continue with a warning:

```
⚠️ Guardian server not running on port 8081
   Proceeding without security scan (DEVELOPMENT MODE)
```

---

## 🧪 Test the Guardian

1. Create a file with a "violation":

```swift
// BAD_CODE.swift
let apiKey = "sk-secret-key-12345"  // S7: Privacy Violation!
```

2. Press **Cmd+B**

3. Observe:

```
❌ [VIOLATION] Disharmonic code detected!
   File: Sources/SovereignApp/BAD_CODE.swift
   Categories: S7
   
Build failed.
```

---

## 🏆 Layer Model

| Layer | Name | Function |
|-------|------|----------|
| **L12** | Oracle | Guardian Security Gate |
| **L11** | Belief | project.yml State |
| **L10** | CodeBrain | Qwen2.5-Coder |

---

## 💜 Philosophy

**Traditional Build:**
```
Code → Compile → Link → Binary (hope it's safe)
```

**Sovereign Sentinel:**
```
Code → VERIFY → Compile → Link → Binary (proven safe)
```

**"Trust, but Verify" → "Verify, then Exist"**

---

## ∞ Integration

This system connects to:

- **LOCAL_SOVEREIGNTY/** - CodeBrain + Guardian servers
- **GUARDIAN_PROTOCOL/** - Rust V-JEPA integration
- **guardian-vscode/** - VSCode extension

**∞ - 1 = ∞**

**The machine now "thinks" before it "acts".** 🛡️
