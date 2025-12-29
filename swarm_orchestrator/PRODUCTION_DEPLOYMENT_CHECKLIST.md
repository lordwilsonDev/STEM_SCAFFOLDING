# 🚀 PRODUCTION DEPLOYMENT CHECKLIST
## Sovereign AI Orchestrator - Mac Mini M1

**Before deploying to production, verify ALL items:**

---

## ✅ PRE-DEPLOYMENT (Day -1)

### **

Hardware Verification**
- [ ] Mac Mini M1 with minimum 16GB RAM
- [ ] Available disk space > 50GB
- [ ] SSD health check passed (`smartctl -a /dev/disk0`)
- [ ] Network connectivity stable
- [ ] Power management: "Prevent computer from sleeping" enabled

### **Software Dependencies**
- [ ] macOS Monterey 12.0+ or Ventura 13.0+
- [ ] Python 3.9+ installed (`python3 --version`)
- [ ] Virtual environment created (`venv/`)
- [ ] All Python packages installed (`pip list`)
- [ ] SQLite3 available (`sqlite3 --version`)

### **Repository State**
- [ ] Git repository clean (no uncommitted changes)
- [ ] All tests passing (`python chaos_tests.py`)
- [ ] Latest code from main branch
- [ ] Version tagged (e.g., `v1.0.0-production`)

---

## ✅ INSTALLATION (Day 0 - Morning)

### **Step 1: Clone & Setup**
```bash
cd /Users/lordwilson/STEM_SCAFFOLDING
git clone <your-repo> swarm_orchestrator  # If not already present
cd swarm_orchestrator
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

- [ ] Repository cloned successfully
- [ ] Virtual environment activated
- [ ] Dependencies installed without errors

### **Step 2: asitop Integration (Optional but Recommended)**
```bash
./deploy_asitop.sh
```

- [ ] asitop repository cloned
- [ ] asitop dependencies installed
- [ ] Daemon plist created
- [ ] Production M4 metrics available

### **Step 3: Run Genesis (Clean State)**
```bash
./lord_protocol_genesis.sh
```

- [ ] All phases completed successfully
- [ ] Baseline sovereignty score >= 8.0
- [ ] No critical warnings in output
- [ ] State databases initialized

---

## ✅ CONFIGURATION (Day 0 - Afternoon)

### **Environment Variables**
Create `.env` file:
```bash
# Worker Configuration
WORKER_POOL_SIZE=4
WORKER_RECYCLE_AFTER_TASKS=100
WORKER_MAX_MEMORY_GB=3.0

# Monitoring
SOVEREIGNTY_CHECK_INTERVAL_SEC=30
METRICS_RETENTION_DAYS=30

# Logging
LOG_LEVEL=INFO
LOG_MAX_SIZE_MB=10

# asitop
ASITOP_ENABLED=true
ASITOP_DAEMON_INTERVAL=30
```

- [ ] `.env` file created
- [ ] Values match hardware capacity
- [ ] Sensitive data (if any) excluded from git

### **Database Paths**
- [ ] `data/swarm_state.db` path verified
- [ ] `data/lssi_metrics.db` path verified
- [ ] Write permissions confirmed
- [ ] Backup location defined

### **Log Rotation**
- [ ] Log directory created (`logs/`)
- [ ] Rotation threshold set (10MB per file)
- [ ] Old logs compressed and archived

---

## ✅ TESTING (Day 0 - Evening)

### **Unit Tests**
```bash
python -m pytest tests/  # If you have unit tests
```

- [ ] All unit tests passing
- [ ] Code coverage > 70% (if measured)

### **Chaos Tests**
```bash
python chaos_tests.py
```

- [ ] Chaos #1: Kill Test - PASS
- [ ] Chaos #2: Flood Test - PASS
- [ ] Chaos #3: Poison Pill - PASS
- [ ] Chaos #4: Coordinator Restart - PASS

### **Sovereignty Analysis**
```bash
./sovereignty analyze
```

- [ ] Sovereignty score >= 9.0
- [ ] All critical POs passing
- [ ] P-core residency > 85%
- [ ] Spawn tax < 100ms

### **Worker Pool Performance**
```bash
./sovereignty test-pool --task-count 50
```

- [ ] All 50 tasks completed
- [ ] Throughput >= 1.5 tasks/sec
- [ ] No worker crashes
- [ ] Memory stable throughout

### **Demo Validation**
```bash
python demo_sovereignty.py
```

- [ ] All 5 demo parts completed
- [ ] No errors in output
- [ ] Final score displayed correctly

---

## ✅ DEPLOYMENT (Day 1 - Morning)

### **Launch Daemon (Background Operation)**
```bash
# Copy daemon plist
cp deployment/com.sovereign.swarm.plist ~/Library/LaunchAgents/

# Load daemon
launchctl load ~/Library/LaunchAgents/com.sovereign.swarm.plist

# Verify running
launchctl list | grep swarm
```

- [ ] Daemon plist copied
- [ ] Daemon loaded successfully
- [ ] Process appears in `launchctl list`
- [ ] Logs being written to `logs/swarm.log`

### **Monitoring Daemon**
```bash
# Start sovereignty monitor
nohup ./sovereignty monitor --interval 30 > logs/monitor.log 2>&1 &
echo $! > data/monitor.pid
```

- [ ] Monitor daemon started
- [ ] PID saved to `data/monitor.pid`
- [ ] Logs appearing in `logs/monitor.log`
- [ ] Auto-remediation active

### **asitop Daemon (if installed)**
```bash
launchctl load ~/Library/LaunchAgents/com.sovereign.asitop.plist
```

- [ ] asitop daemon loaded
- [ ] Metrics being collected
- [ ] Real P-core data available

---

## ✅ VALIDATION (Day 1 - Afternoon)

### **Health Check**
Wait 30 minutes, then:
```bash
# Check sovereignty score
./sovereignty analyze

# Check logs for errors
tail -100 logs/swarm.log | grep ERROR

# Check metrics database
sqlite3 data/lssi_metrics.db "SELECT COUNT(*) FROM layer4_thermal;"
```

- [ ] Sovereignty score stable or improving
- [ ] No ERROR messages in logs
- [ ] Metrics being recorded (count increasing)

### **Load Test**
```bash
# Submit 100 tasks
./sovereignty test-pool --task-count 100
```

- [ ] All tasks completed
- [ ] No memory leaks
- [ ] Thermal stability maintained
- [ ] Performance consistent

### **Failure Recovery Test**
```bash
# Kill a worker
pkill -f "python.*worker" | head -1

# Wait 60 seconds
sleep 60

# Check if recovered
./sovereignty analyze
```

- [ ] Worker respawned automatically
- [ ] Task queue recovered
- [ ] No permanent state loss

---

## ✅ MONITORING SETUP (Day 1 - Evening)

### **Daily Checks**
Create cron job or launchd timer:
```bash
# Daily genesis (clean state)
0 3 * * * /Users/lordwilson/STEM_SCAFFOLDING/swarm_orchestrator/lord_protocol_genesis.sh >> /tmp/genesis.log 2>&1
```

- [ ] Daily genesis scheduled
- [ ] Email/alert on genesis failure configured

### **Metrics Review**
```bash
# Check sovereignty trend
./sovereignty roadmap --current-score $(./sovereignty analyze | grep SCORE | awk '{print $4}')
```

- [ ] Sovereignty score tracked daily
- [ ] Degradation alerts configured
- [ ] Improvement targets set

### **Disk Space Monitoring**
```bash
# Alert if < 10GB free
df -H /Users/lordwilson/STEM_SCAFFOLDING | awk 'NR==2 {if ($4+0 < 10) print "LOW DISK"}'
```

- [ ] Disk space alert configured
- [ ] Log rotation working
- [ ] Database growth acceptable

---

## ✅ DOCUMENTATION (Day 2)

### **Production Runbook**
- [ ] README.md updated with production info
- [ ] Deployment procedure documented
- [ ] Troubleshooting guide created
- [ ] Emergency contacts listed

### **Operational Procedures**
- [ ] How to check status
- [ ] How to restart services
- [ ] How to roll back changes
- [ ] How to restore from backup

### **Disaster Recovery**
- [ ] Database backup procedure documented
- [ ] State recovery procedure tested
- [ ] Rollback procedure validated
- [ ] Contact escalation defined

---

## ✅ PRODUCTION READY CRITERIA

**System must meet ALL of these:**

- [x] Sovereignty score >= 9.0
- [x] All 4 chaos tests passing
- [x] Daemons running for 24 hours without crash
- [x] Metrics being collected successfully
- [x] Auto-remediation working
- [x] P-core enforcement active
- [x] Worker pool operational
- [x] State persistence validated
- [x] Documentation complete
- [x] Team trained on operations

**If ANY criteria not met, DO NOT deploy to production.**

---

## 🚨 ROLLBACK PROCEDURE

If production issues occur:

```bash
# 1. Stop all daemons
launchctl unload ~/Library/LaunchAgents/com.sovereign.swarm.plist
launchctl unload ~/Library/LaunchAgents/com.sovereign.asitop.plist
kill $(cat data/monitor.pid)

# 2. Restore state database
cp data/swarm_state.db.backup.TIMESTAMP data/swarm_state.db

# 3. Git rollback
git checkout TAG_PREVIOUS_STABLE
./lord_protocol_genesis.sh

# 4. Restart services
launchctl load ~/Library/LaunchAgents/com.sovereign.swarm.plist
```

- [ ] Rollback procedure tested in staging
- [ ] Backup retention policy defined (keep last 7 days)
- [ ] Rollback trigger criteria documented

---

## 📊 SUCCESS METRICS

**Week 1:**
- Sovereignty score: >= 9.0
- Uptime: >= 95%
- Task success rate: >= 99%
- Mean task latency: < 3s

**Month 1:**
- Sovereignty score: >= 9.3
- Uptime: >= 99%
- Task success rate: >= 99.5%
- Zero production incidents

**Quarter 1:**
- Sovereignty score: >= 9.6
- Complete autonomous operation
- Economic ROI: >= 100x validated
- Feature set expanded per roadmap

---

## 🏆 PRODUCTION CERTIFICATION

**Certified by:** ___________________________  
**Date:** ___________________________  
**Sovereignty Score:** ___________________________  
**Approved for:** [ ] Staging  [ ] Production  [ ] Critical Infrastructure

**Signature:** ___________________________

---

**Next Review:** 30 days from deployment  
**Emergency Contact:** [Your contact info]  
**Escalation Path:** [Define who to contact for critical issues]
