#!/system/bin/sh
# Installed as /data/adb/service.d/20-early-home.sh (Magisk, root, runs ~11s uptime).
# Waits until sys.boot_completed=1 (user unlocked) then sends the HOME intent immediately,
# earlier than the system's own late HOME launch. Reversible: delete the script.
L=/data/local/tmp/a5l-early-home.log
echo "== start uptime=$(cut -d' ' -f1 /proc/uptime)" > $L
i=0
while [ "$(getprop sys.boot_completed)" != "1" ] && [ $i -lt 120 ]; do
    sleep 1
    i=$((i+1))
done
sleep 0.2
out=$(am start -a android.intent.action.MAIN -c android.intent.category.HOME 2>&1)
echo "boot_completed uptime=$(cut -d' ' -f1 /proc/uptime) :: $out" >> $L
echo "== done" >> $L
