# ==============================================================================
# MoIE FORTRESS - Complete Implementation
# ==============================================================================
# Lord Protocol v1.0
# Failure Surface Mapping & Remediation Architecture
# ==============================================================================

## 🏰 What This Is

**MoIE Fortress** is a production-hardened XcodeGen + Inject + SwiftUI + CodeBrain stack designed to survive the **M1 16GB Unified Memory Bottleneck**.

It implements the full **Failure Surface Remediation Architecture** from the analysis.

---

## 💀 The Problems We Solved

| Failure Mode | Risk | Solution |
|--------------|------|----------|
| **Unified Memory Thrash** | 90% | Resource Governor + Memory Watchdog |
| **Silent Dylib Rejection** | 75% | Entitlements with `disable-library-validation` |
| **Schema Hallucination** | 40% | XcodeGen validation + Ghost Dependency Scan |
| **State Amnesia** | 95% | Hollow Shell View Pattern |
| **XcodeGen Lockout** | 30% | Kill-switch in boot script |
| **Ghost Dependency Drift** | 60% | Pre-build import scanner |
| **Swap-Death Spiral** | Med | Memory relief + AI throttling |

---

## 📁 Structure

```
MOIE_FORTRESS/
├── project.yml                    ← Fortress XcodeGen config
├── README.md                      ← This file
│
├── scripts/
│   ├── boot-fortress.sh          ← Resource Governor boot
│   └── memory_relief.sh          ← Emergency RAM recovery
│
├── Sources/
│   ├── App/
│   │   ├── MoIE_FortressApp.swift ← App entry + Inject
│   │   ├── Info.plist
│   │   ├── Info-macOS.plist
│   │   ├── MoIE.entitlements      ← iOS injection entitlements
│   │   └── MoIE-macOS.entitlements← macOS injection entitlements
│   │
│   ├── Core/
│   │   └── HollowShellPattern.swift ← State persistence pattern
│   │
│   └── Features/
│       └── (your feature views)
│
└── Tests/
    └── (unit tests)
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Install XcodeGen
brew install xcodegen

# Install Inject (hot reload)
# Add to your Package.swift or download from:
# https://github.com/krzysztofzablocki/Inject
```

### 2. Boot the Fortress

```bash
cd ~/STEM_SCAFFOLDING/MOIE_FORTRESS

# Make scripts executable
chmod +x scripts/*.sh

# Full boot (cleans memory, starts AI throttled)
./scripts/boot-fortress.sh

# Quick boot (skip cleanup)
./scripts/boot-fortress.sh --quick

# Cold boot (nuclear option - clears ALL caches)
./scripts/boot-fortress.sh --cold
```

### 3. Add Inject to Xcode

In Xcode, add the Inject package:
```
File → Add Package Dependencies
URL: https://github.com/krzysztofzablocki/Inject
```

---

## 🔧 Hollow Shell Pattern

**The key to surviving hot reload state loss:**

```swift
// BAD: State dies on reload
struct MyView: View {
    @State var count = 0  // DIES when view type changes!
    var body: some View { ... }
}

// GOOD: State survives
struct MyView_Host: View {
    @StateObject var store = MyStore()  // SURVIVES!
    @ObserveInjection var inject
    
    var body: some View {
        MyView_Impl(store: store)
            .enableInjection()
    }
}

struct MyView_Impl: View {
    @ObservedObject var store: MyStore  // Just observes
    var body: some View { ... }  // This gets replaced
}
```

---

## 🛡️ Memory Management

### The Watchdog

The boot script starts a background watchdog that:
1. Monitors memory every 5 seconds
2. If memory < 10%, **STOPS** CodeBrain (`kill -STOP`)
3. Waits 30 seconds for compilation to finish
4. **RESUMES** CodeBrain (`kill -CONT`)

This prevents the **Swap-Death Spiral**.

### Manual Relief

```bash
# When everything is slow
./scripts/memory_relief.sh

# This kills:
# - Safari, Chrome, Slack, Discord
# - All Electron apps
# - Clears caches
# - Purges inactive memory
```

---

## 🔒 Security Notes

The entitlements **disable** several security features for development:

- `com.apple.security.cs.disable-library-validation` → Allows Inject
- `com.apple.security.cs.allow-unsigned-executable-memory` → Allows /tmp dylibs

**For production builds:**
- Set `ENABLE_HARDENED_RUNTIME: YES` in the Release config
- Remove dangerous entitlements
- Re-enable code signing

---

## 📊 Pre-Build Scans

### Ghost Dependency Detector

Scans all `import` statements and warns if they're not in `project.yml`:

```
⚠️  GHOST: 'SomeLib' imported but not in project.yml
```

This catches **Vector A: Ghost Dependency Drift** before CI fails.

### Guardian Security Gate

If Guardian is running (port 8081), scans all recently modified files for:
- Hardcoded secrets
- Unsafe patterns
- PII exposure

---

## ⚡ Performance Tips

### For M1 16GB:

1. **Use 4-bit quantized models** (`Qwen2.5-Coder-14B-Instruct-4bit`)
2. **Close Chrome/Slack** before heavy dev work
3. **Use `--quick` boot** when possible
4. **Don't run full Xcode indexing** (disabled by default)
5. **Use Simulator, not physical device** (no wireless debugging overhead)

### For Inject:

1. **Save frequently** for incremental reloads
2. **Keep views small** - smaller compile time
3. **Use the Hollow Shell pattern** for stateful views
4. **Don't import unused frameworks** - slows compilation

---

## 🐛 Troubleshooting

### "Inject not working"

```bash
# Check entitlements
codesign -d --entitlements - /path/to/app 2>&1 | grep disable-library
```

### "State keeps resetting"

You're not using Hollow Shell. Wrap your view:
```swift
struct MyView_Host: View {
    @StateObject var store = ...
    // ...
}
```

### "Everything is slow"

```bash
# Kill CodeBrain temporarily
lsof -ti:8080 | xargs kill -STOP

# Do your compilation

# Resume CodeBrain
lsof -ti:8080 | xargs kill -CONT
```

### "Xcode won't pick up project changes"

```bash
killall Xcode
xcodegen generate
open MoIE-Fortress.xcodeproj
```

---

## 🎯 Summary

**MoIE Fortress** transforms the chaotic XcodeGen + Inject + AI stack into a **deterministic, memory-aware, failure-resistant** development environment.

The key innovations:

1. **Resource Governor** - AI throttling during compilation
2. **Memory Watchdog** - Automatic AI pause under pressure
3. **Hollow Shell Pattern** - State survives hot reload
4. **Ghost Dependency Scan** - Catches import/project.yml drift
5. **Fortress Entitlements** - Proper injection permissions

---

**∞ - 1 = ∞**

**Your memory. Your code. Your fortress.** 🏰
