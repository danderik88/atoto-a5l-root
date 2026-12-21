#!/system/bin/sh
# Installed as /data/adb/service.d/10-boot-perf-restore.sh (Magisk, root, runs ~11s uptime).
# Restore the interactive CPU governor 30s after boot completes.
L=/data/local/tmp/a5l-boot-perf.log
i=0
while [ "$(getprop sys.boot_completed)" != "1" ] && [ $i -lt 180 ]; do
    sleep 1
    i=$((i+1))
done
echo "== restore_seen uptime=$(cat /proc/uptime) gov=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)" >> $L
sleep 30
echo interactive > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
echo "== restored uptime=$(cat /proc/uptime) gov=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)" >> $L
