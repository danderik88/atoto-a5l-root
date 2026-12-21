#!/system/bin/sh
# Installed as /data/adb/post-fs-data.d/10-boot-perf.sh (Magisk, root, runs ~5.4s uptime).
# Performance CPU governor during cold boot + skip the HCN boot animation (PNG sequence).
# Restored / logged by a5l-boot-perf-restore.sh (service.d); log: /data/local/tmp/a5l-boot-perf.log
L=/data/local/tmp/a5l-boot-perf.log
echo "== postfs uptime=$(cat /proc/uptime)" > $L
echo "gov_before=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)" >> $L
echo performance > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
echo "gov_after=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)" >> $L
resetprop debug.sf.nobootanimation 1 2>>$L || setprop debug.sf.nobootanimation 1 2>>$L
echo "nobootanim=$(getprop debug.sf.nobootanimation)" >> $L
