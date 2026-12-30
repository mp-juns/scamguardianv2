set -euCo pipefail
umask 077
cd ~/Aeye_Research/experiments/P53_integration
. ./env.sh
test ! -e "$D/run"
date -u '+UTC %Y-%m-%d %H:%M:%S'
TZ=Asia/Seoul date '+KST %Y-%m-%d %H:%M:%S'
echo '$ "$A" -Bu "$D/local53.py" --once'
"$A" -Bu "$D/local53.py" --once 2> >(python3 -Bu "$D/cleanlog.py" > "$D/evidence/local.stderr") | python3 -Bu "$D/cleanlog.py" |tee "$D/evidence/local.stdout" |grep --line-buffered -E '^P53 |^ACTUAL|^START|^head '
