#!/usr/bin/env sh
# Cinema grade for the hero slides: warm "golden hour" balance, a little contrast, vignette, fine grain.
# Writes static/img/hero/<name>-{768,1280,1920}.{avif,webp} (landscape) and <name>-m.{avif,webp} (portrait crop for phones).
#   sh tools/grade.sh <raw 1920x1080 png> <name> <portrait centre x in the raw, px>
# Needs ffmpeg with libaom-av1 and libwebp. Grain is added after scaling so it stays fine at every size.
set -e
RAW="$1"; NAME="$2"; CX="${3:-960}"
O="$(dirname "$0")/../static/img/hero"
mkdir -p "$O"
GRADE="colorbalance=rs=.05:gs=.015:bs=-.05:rm=.03:gm=.01:bm=-.04:rh=.02:bh=-.03,eq=contrast=1.05:saturation=1.06:gamma=0.98,vignette=angle=PI/5"
GRAIN="noise=alls=4:allf=u"

enc() {  # $1 filter, $2 output stem
  ffmpeg -hide_banner -loglevel error -y -i "$RAW" -vf "$1,$GRAIN" -frames:v 1 -c:v libwebp -quality 78 "$2.webp"
  ffmpeg -hide_banner -loglevel error -y -i "$RAW" -vf "$1,$GRAIN,format=yuv420p" -frames:v 1 -c:v libaom-av1 -still-picture 1 -crf 34 -cpu-used 4 "$2.avif"
}
for W in 768 1280 1920; do
  enc "$GRADE,scale=$W:-2:flags=lanczos" "$O/$NAME-$W"
done
# Portrait 9:16 crop from the full height, centred on CX (kept inside the frame).
PW=608
X=$(( CX - PW / 2 )); [ "$X" -lt 0 ] && X=0; [ "$X" -gt $(( 1920 - PW )) ] && X=$(( 1920 - PW ))
enc "crop=$PW:1080:$X:0,$GRADE" "$O/$NAME-m"
ls -l "$O/$NAME"-* | awk '{print $5, $NF}'
