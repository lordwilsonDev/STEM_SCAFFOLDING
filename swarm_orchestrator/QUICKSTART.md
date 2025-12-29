# 🚀 QUICK START GUIDE - From Zero to Sovereign in 30 Minutes

**For absolute beginners. No prior knowledge assumed.**

---

## ⚡ THE 30-MINUTE PATH

### **Minute 0-5: System Check**

**Do you have:**
- [ ] Mac Mini M1 (or M2/M4)
- [ ] macOS 12+ (Monterey or newer)
- [ ] 16GB RAM minimum
- [ ] 50GB free disk space
- [ ] Terminal app (comes with macOS)

**If yes to all → proceed!**

---

### **Minute 5-10: Installation**

**Open Terminal** (Cmd+Space, type "Terminal", press Enter)

**Copy-paste these commands ONE AT A TIME:**

```bash
# 1. Go to your home folder
cd ~

# 2. Create workspace (if doesn't exist)
mkdir -p STEM_SCAFFOLDING
cd STEM_SCAFFOLDING

# 3. Download the system (if not already there)
# If you already have it, skip to step 4
# git clone <your-repo-url> swarm_orchestrator

# 4. Enter the directory
cd swarm_orchestrator

# 5. Create Python environment
python3 -m venv venv

# 6. Activate environment (you'll see (venv) in your prompt)
source venv/bin/activate

# 7. Install dependencies
pip install psutil plotly

# 8. Make scripts executable
chmod +x sovereignty
chmod +x lord_protocol_genesis.sh
chmod +x deploy_asitop.sh
chmod +x dashboard.py

echo "✅ Installation complete!"
```

**Expected output:** Should see "✅ Installation complete!" with no errors.

**If you see errors:** See troubleshooting section at bottom.

---

### **Minute 10-15: First Run**

**Run the demo:**

```bash
python demo_sovereignty.py
```

**What you'll see:**
- System initializing
- Metrics being collected
- Worker pool starting
- Sovereignty score calculated
- Final report

**Your first sovereignty score!** (Should be 8.0-9.0/10)

---

### **Minute 15-20: Understanding Your Score**

**Check what the score means:**

```bash
./sovereignty analyze
```

**You'll see a report like:**

```
PO-01  Queue Drain Time      ✅  6.0s    (Pass)
PO-02  Worker Spawn Rate     ✅  0.4/s   (Pass)
PO-04  P-Core Residency      ⚠️  50%     (Warning - can improve!)
...

TOTAL SOVEREIGNTY SCORE: 8.8/10.0
```

**Green ✅ = Good**  
**Yellow ⚠️ = Can improve**  
**Red ❌ = Needs fixing**

---

### **Minute 20-25: Make It Better**

**Improve your score (optional but recommended):**

```bash
# Get production metrics (better P-core measurement)
./deploy_asitop.sh

# Run clean-up script
./lord_protocol_genesis.sh

# Check score again
./sovereignty analyze
```

**New score should be higher!** (8.8 → 9.2+)

---

### **Minute 25-30: Real-Time Monitoring**

**See it running live:**

```bash
python dashboard.py
```

**Press 'q' to quit when done.**

You'll see:
- Live sovereignty score
- CPU temperature
- P-core usage
- Worker status
- All updating every 5 seconds

---

## 🎓 WHAT YOU JUST DID

**You installed and ran:**
1. A sovereign AI orchestrator
2. Real system metrics collection
3. Mathematical proof of system health
4. Live monitoring dashboard

**On a $600 Mac Mini. No cloud. No subscription.**

---

## 🎯 NEXT STEPS (Choose Your Path)

### **Path A: I Just Want It To Work**
```bash
# Run this daily
./lord_protocol_genesis.sh

# Start monitoring
./sovereignty monitor --interval 30

# Done! It runs in background.
```

### **Path B: I Want To Understand It**
1. Read: `README.md`
2. Read: `OBSIDIAN_MANIFESTO.md`
3. Run: `./sovereignty roadmap`

### **Path C: I Want To Customize It**
1. Read: `DOCUMENTATION_INDEX.md` (master guide)
2. Explore: `src/` directory (all the code)
3. Read: `LORD_PROTOCOL_EXECUTION.md` (deep technical)

### **Path D: I Want Production Deployment**
1. Read: `PRODUCTION_DEPLOYMENT_CHECKLIST.md`
2. Follow all checkboxes
3. Deploy with confidence

---

## 🆘 TROUBLESHOOTING

### **"command not found: python3"**

**Fix:**
```bash
# Install Homebrew (package manager)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python
brew install python@3.11
```

### **"Permission denied" errors**

**Fix:**
```bash
# Make sure you own the files
sudo chown -R $USER ~/STEM_SCAFFOLDING/swarm_orchestrator
```

### **"Import error: No module named psutil"**

**Fix:**
```bash
# Make sure venv is activated (see (venv) in prompt)
source venv/bin/activate

# Install again
pip install psutil plotly
```

### **"Sovereignty score is LOW (<7.0)"**

**This is normal on first run!** Follow "Make It Better" steps above.

### **"Dashboard shows errors"**

**Check:**
```bash
# View logs
cat logs/*.log

# Re-run genesis
./lord_protocol_genesis.sh
```

---

## 📚 LEARNING RESOURCES

**By Experience Level:**

**Beginner** (You are here!)
- [ ] This quick start
- [ ] `README.md`
- [ ] Run `python demo_sovereignty.py`

**Intermediate** (Week 1)
- [ ] `ASITOP_INTEGRATION.md`
- [ ] `./sovereignty analyze` daily
- [ ] Understand the 10 proof obligations

**Advanced** (Month 1)
- [ ] `OBSIDIAN_MANIFESTO.md`
- [ ] `LORD_PROTOCOL_EXECUTION.md`
- [ ] Deploy to production

**Expert** (Ongoing)
- [ ] Read source code in `src/`
- [ ] Customize for your workload
- [ ] Contribute improvements

---

## ✅ SUCCESS CHECKLIST

**After 30 minutes, you should have:**

- [x] System installed (no errors)
- [x] Demo completed successfully
- [x] Sovereignty score visible (8.0+/10)
- [x] Dashboard works (press 'q' to quit)
- [x] Understand basic commands

**If all checked → YOU'RE READY!** 🎉

**If not all checked → See troubleshooting above or check `DOCUMENTATION_INDEX.md`**

---

## 🎯 DAILY WORKFLOW (After Setup)

**Morning:**
```bash
cd ~/STEM_SCAFFOLDING/swarm_orchestrator
source venv/bin/activate
./sovereignty analyze
# Check score is stable/improving
```

**During work:**
```bash
# Optional: Watch live
python dashboard.py
```

**End of day:**
```bash
# Check logs for issues
tail -50 logs/swarm.log
```

**Weekly:**
```bash
# Clean state
./lord_protocol_genesis.sh
```

---

**Time to completion:** 30 minutes  
**Difficulty:** Beginner  
**Cost:** $0 (after Mac Mini purchase)  
**Effort:** Copy-paste commands  

**Welcome to sovereignty!** 🏔️✨
