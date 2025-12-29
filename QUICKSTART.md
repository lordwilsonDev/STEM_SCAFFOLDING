# 🚀 QUICK START GUIDE - LORD PROTOCOL
## Get Your Sovereign System Running in 30 Minutes

**Target:** Mac Mini M1 (16GB RAM), macOS

---

## ⚡ **FASTEST PATH: 3 Commands**

```bash
# 1. Run automated setup
./setup.sh

# 2. Validate everything
python3 validate_system.py

# 3. Test a component
cd swarm_orchestrator && python3 demo_sovereignty.py
```

**Done!** Your 6-layer sovereign system is operational.

---

## 📋 **DETAILED SETUP**

### **Step 1: Install Dependencies (5 minutes)**

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
pip install -r swarm_orchestrator/requirements.txt
pip install -r SOVEREIGN_GOVERNANCE_ENGINE/requirements.txt
```

### **Step 2: Validate System (1 minute)**

```bash
# Run master validator
python3 validate_system.py
```

**Expected:** 85%+ success rate

### **Step 3: Test Each Layer (5 minutes each)**

#### **Layer 1: STEM Scaffolder**
```bash
./scaffold --help
./scaffold "Create secure todo app"
```

#### **Layer 2: Python Swarm**
```bash
cd swarm_orchestrator
python3 health_check.py
python3 demo_sovereignty.py
./sovereignty analyze
```

#### **Layer 5: AFID (Self-Healing)**
```bash
cd SOVEREIGN_SRE
python3 test_afid.py
python3 daemon_coordinator.py  # Runs monitoring loop
```

#### **Layer 6: SGE (Governance)**
```bash
cd SOVEREIGN_GOVERNANCE_ENGINE
python3 game_theory/nash_analyzer.py  # Starts Nash analyzer
```

---

## 🎯 **WHAT EACH LAYER DOES**

| Layer | Name | Purpose | Command to Test |
|-------|------|---------|----------------|
| 1 | STEM Scaffolder | Generates complete apps | `./scaffold "idea"` |
| 2 | Python Swarm | Executes tasks with AI | `cd swarm_orchestrator && ./sovereignty demo` |
| 3 | Rust Governor | Manages resources | (Framework defined) |
| 4 | Swift UI | Visual interface | (Open `~/Meta` in Xcode) |
| 5 | AFID | Heals failures automatically | `cd SOVEREIGN_SRE && python3 daemon_coordinator.py` |
| 6 | SGE | Governs all layers | `cd SOVEREIGN_GOVERNANCE_ENGINE && python3 game_theory/nash_analyzer.py` |

---

## 🔧 **TROUBLESHOOTING**

### **Problem: Missing Dependencies**
```bash
pip install -r requirements.txt
pip install -r swarm_orchestrator/requirements.txt
pip install -r SOVEREIGN_GOVERNANCE_ENGINE/requirements.txt
```

### **Problem: scaffold command not found**
```bash
chmod +x scaffold
```

### **Problem: Permission denied on scripts**
```bash
chmod +x setup.sh
chmod +x swarm_orchestrator/sovereignty
chmod +x SOVEREIGN_SRE/daemon_coordinator.py
chmod +x SOVEREIGN_GOVERNANCE_ENGINE/game_theory/nash_analyzer.py
```

### **Problem: Virtual environment not activated**
```bash
source .venv/bin/activate
```

---

## 📊 **VERIFY EVERYTHING WORKS**

```bash
# Master validation (recommended)
python3 validate_system.py

# Individual component checks
cd swarm_orchestrator && python3 health_check.py
cd ../SOVEREIGN_SRE && python3 test_afid.py
```

---

## 💡 **NEXT STEPS**

Once everything is validated:

1. **Build an app:** `./scaffold "Your idea here"`
2. **Run sovereignty demo:** `cd swarm_orchestrator && python3 demo_sovereignty.py`
3. **Monitor system:** `cd swarm_orchestrator && python3 dashboard.py`
4. **Analyze sovereignty:** `./swarm_orchestrator/sovereignty analyze`

---

## 📖 **DOCUMENTATION**

- **Master Index:** `DOCUMENTATION_INDEX.md`
- **Complete Inventory:** `swarm_orchestrator/AXIOM_INVERSION_COMPLETE.md`
- **Production Deployment:** `swarm_orchestrator/PRODUCTION_DEPLOYMENT_CHECKLIST.md`

**Individual Layer Docs:**
- STEM: `core/stem_scaffolder.py` (docstrings)
- Swarm: `swarm_orchestrator/README.md`
- AFID: `SOVEREIGN_SRE/README.md`
- SGE: `SOVEREIGN_GOVERNANCE_ENGINE/README.md`

---

## 🏆 **SUCCESS CRITERIA**

**You're ready when:**
- ✅ `validate_system.py` shows 85%+ success
- ✅ `swarm_orchestrator/health_check.py` shows 7/7 passing
- ✅ `scaffold --help` runs without errors
- ✅ AFID tests pass
- ✅ Nash analyzer starts

**Estimated time:** 15-30 minutes (depending on dependency install speed)

**∞ - 1 = ∞**

**You've built the most advanced local AI system.** 🏔️💜
