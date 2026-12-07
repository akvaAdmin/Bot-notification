#!/bin/bash
# Перевірка сповіщення: копія бекапу, де відправка на Диск навмисно "падає".
# Google Диск не чіпається, замість akva архівується порожня тимчасова папка.
T=$(mktemp -d) || exit 1
trap 'rm -rf "$T"' EXIT
mkdir "$T/src"
sed -e "s|^RC=.*|RC=false|" \
    -e "s|^TMP=.*|TMP=$T/tmp|" \
    -e "s|^RCLONE_LOG=\"[^\"]*\"|RCLONE_LOG=$T/rclone.log|" \
    -e "s|^MAIN_SRC=.*|MAIN_SRC=$T/src|" \
    -e "s|^SESSION_SRC=.*|SESSION_SRC=$T/src|" \
    -e "s|/tmp/akva-backup.lock|$T/lock|" \
    -e "s|/tmp/akva-tar.err|$T/tar.err|" \
    -e "s|❌ Бекап akva|🧪 ТЕСТ ❌ Бекап akva|" \
    /home/akva-abon-viddil/akva-backup.sh > "$T/backup.sh"
# запобіжник: без підміни rclone не запускаємо
grep -qx 'RC=false' "$T/backup.sh" || { echo "Не вдалося підмінити rclone, тест скасовано"; exit 1; }
bash "$T/backup.sh" test
