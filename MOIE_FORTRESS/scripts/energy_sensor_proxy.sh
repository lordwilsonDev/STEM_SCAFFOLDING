#!/bin/bash
# ==============================================================================
# ENERGY SENSOR PROXY - Thermal Telemetry
# ==============================================================================
# Lord Protocol v1.0
#
# PURPOSE:
#   Runs as root (via LaunchDaemon) to access powermetrics thermal data.
#   Writes to a world-readable file for the Circuit Breaker daemon.
#
# INSTALL:
#   1. Copy this script to /usr/local/bin/energy_sensor_proxy.sh
#   2. chmod +x /usr/local/bin/energy_sensor_proxy.sh
#   3. Install the LaunchDaemon plist (see below)
#
# ==============================================================================

OUTPUT_FILE="/tmp/energy_breaker_thermal_signal"
INTERVAL=5000  # 5 seconds in milliseconds

# Ensure output file exists and is readable
touch "$OUTPUT_FILE"
chmod 644 "$OUTPUT_FILE"

echo "$(date): Energy Sensor Proxy starting..." >> /tmp/energy_sensor_proxy.log

# Run powermetrics and stream thermal data
# -i: interval in ms
# -s thermal: only thermal sensors (reduces overhead)
# --show-process-energy: off to save CPU
/usr/bin/powermetrics \
    -i "$INTERVAL" \
    -s thermal \
    --show-process-energy \
    2>/dev/null \
| while IFS= read -r line; do
    # Filter for thermal pressure line
    if [[ "$line" == *"pressure level"* ]]; then
        # Overwrite file with latest reading
        echo "$line" > "$OUTPUT_FILE"
    fi
done
