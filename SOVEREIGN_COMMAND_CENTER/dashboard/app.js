// Sovereign Command Center - JavaScript
// Lord Protocol v2.0

const API_BASE = 'http://127.0.0.1:8888';
let ws = null;
let startTime = Date.now();

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('🏰 Sovereign Command Center initializing...');
    connectWebSocket();
    refreshAll();
    setInterval(updateUptime, 1000);
    setInterval(refreshAll, 5000);
});

// WebSocket Connection
function connectWebSocket() {
    try {
        ws = new WebSocket('ws://127.0.0.1:8888/ws');
        ws.onopen = () => addLog('WebSocket connected', 'info');
        ws.onmessage = (event) => handleTelemetry(JSON.parse(event.data));
        ws.onclose = () => {
            addLog('WebSocket disconnected, reconnecting...', 'warn');
            setTimeout(connectWebSocket, 3000);
        };
        ws.onerror = () => console.log('WebSocket error, using polling');
    } catch (e) {
        console.log('WebSocket not available, using polling');
    }
}

// Handle Telemetry Data
function handleTelemetry(data) {
    updateSystemMetrics(data.system);
    updateBreaker(data.breaker);
    updateServices(data.services);
    updateModels(data.models);
    document.getElementById('lastUpdate').textContent =
        `Last update: ${new Date().toLocaleTimeString()}`;
}

// Update System Metrics
function updateSystemMetrics(system) {
    if (!system) return;

    const memValue = document.getElementById('memoryValue');
    const memBar = document.getElementById('memoryBar');
    const cpuValue = document.getElementById('cpuValue');
    const cpuBar = document.getElementById('cpuBar');
    const thermalValue = document.getElementById('thermalValue');

    memValue.textContent = `${system.memory_used_percent.toFixed(1)}%`;
    memBar.style.width = `${system.memory_used_percent}%`;
    memBar.style.background = getGradient(system.memory_used_percent);

    cpuValue.textContent = `${system.cpu_percent.toFixed(1)}%`;
    cpuBar.style.width = `${Math.min(system.cpu_percent, 100)}%`;

    thermalValue.textContent = system.thermal_state;
    thermalValue.className = `metric-value ${system.thermal_state.toLowerCase()}`;
}

// Update Breaker Status
function updateBreaker(breaker) {
    if (!breaker) return;

    const state = document.getElementById('breakerState');
    const pill = document.getElementById('overallStatus');

    state.textContent = breaker.state.toUpperCase();
    state.className = `metric-value breaker-state ${breaker.state}`;

    if (breaker.state === 'nominal') {
        pill.className = 'status-pill';
        pill.querySelector('.status-text').textContent = 'OPERATIONAL';
    } else if (breaker.state === 'warning') {
        pill.className = 'status-pill warning';
        pill.querySelector('.status-text').textContent = 'DEGRADED';
    } else {
        pill.className = 'status-pill critical';
        pill.querySelector('.status-text').textContent = 'ALERT';
    }
}

// Update Services
function updateServices(services) {
    if (!services) return;

    const grid = document.getElementById('servicesGrid');
    grid.innerHTML = services.map(svc => `
        <div class="service-card ${svc.status}">
            <div class="service-indicator"></div>
            <span class="service-name">${svc.name}</span>
            <span class="service-port">:${svc.port}</span>
            ${svc.latency_ms > 0 ? `<span class="service-latency">${svc.latency_ms.toFixed(0)}ms</span>` : ''}
        </div>
    `).join('');
}

// Update Models
function updateModels(models) {
    if (!models) return;

    const grid = document.getElementById('modelsGrid');
    grid.innerHTML = models.map(m => `
        <div class="model-card">
            <span class="model-icon">🧠</span>
            <span class="model-name">${m.name}</span>
            <span class="model-size">${m.size_gb.toFixed(1)}GB</span>
        </div>
    `).join('');
}

// Add Log Entry
function addLog(message, level = 'info') {
    const container = document.getElementById('logContainer');
    const time = new Date().toLocaleTimeString();
    const entry = document.createElement('div');
    entry.className = `log-entry log-${level}`;
    entry.innerHTML = `<span class="log-time">[${time}]</span> ${message}`;
    container.insertBefore(entry, container.firstChild);

    // Keep only last 50 entries
    while (container.children.length > 50) {
        container.removeChild(container.lastChild);
    }
}

// Refresh All Data
async function refreshAll() {
    try {
        const response = await fetch(`${API_BASE}/api/telemetry`);
        if (response.ok) {
            const data = await response.json();
            handleTelemetry(data);
        }
    } catch (e) {
        // Fallback to direct checks
        checkServicesDirect();
    }
}

// Direct Service Checks (fallback)
async function checkServicesDirect() {
    const services = [
        { name: 'guardian', port: 8080 },
        { name: 'ollama', port: 11434 },
        { name: 'redis', port: 6379 },
        { name: 'axiom_bridge', port: 8005 },
        { name: 'homarr', port: 7575 },
    ];

    const results = await Promise.all(services.map(async svc => {
        try {
            const start = performance.now();
            await fetch(`http://127.0.0.1:${svc.port}`, { mode: 'no-cors', timeout: 2000 });
            return { ...svc, status: 'healthy', latency_ms: performance.now() - start };
        } catch {
            return { ...svc, status: 'down', latency_ms: -1 };
        }
    }));

    updateServices(results);
}

// Update Uptime
function updateUptime() {
    const seconds = Math.floor((Date.now() - startTime) / 1000);
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = seconds % 60;
    document.getElementById('uptime').textContent =
        `Uptime: ${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

// Get Gradient by Value
function getGradient(value) {
    if (value < 50) return 'linear-gradient(90deg, #10b981, #06b6d4)';
    if (value < 75) return 'linear-gradient(90deg, #06b6d4, #f59e0b)';
    if (value < 85) return 'linear-gradient(90deg, #f59e0b, #ef4444)';
    return 'linear-gradient(90deg, #ef4444, #dc2626)';
}

// Quick Actions
function triggerRecovery() {
    addLog('⚠️ Manual recovery triggered...', 'warn');
    fetch(`${API_BASE}/api/recovery/trigger`, { method: 'POST' }).catch(() => { });
}

function unloadModels() {
    addLog('📤 Unloading non-essential models...', 'info');
    fetch('http://127.0.0.1:11434/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: 'llama3:latest', prompt: '', keep_alive: '0' })
    }).catch(() => { });
}

function tripBreaker() {
    if (confirm('⚠️ This will trigger protective hibernation. Continue?')) {
        addLog('⚠️ Manual breaker trip requested!', 'error');
    }
}
