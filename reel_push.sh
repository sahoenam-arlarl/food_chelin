#!/bin/sh
# 완성한 영상을 reel/<날짜>-top5 브랜치로 올려 발행을 예약한다. main에는 영상이 쌓이지 않는다.
# 사용법: sh reel_push.sh <날짜>-top5 <작업 폴더>   (작업 폴더에 data.json, caption.txt, reel.mp4)
set -eu
slug=$1; work=$2; tmp=$(mktemp -d)
git fetch -q origin main
[ -s "$work/data.json" ]
git worktree add -q --detach "$tmp" origin/main
trap 'git worktree remove --force "$tmp"' EXIT
mkdir -p "$tmp/reels/$slug"
cp "$work/reel.mp4" "$work/caption.txt" "$work/data.json" "$tmp/reels/$slug/"
[ ! -e "$work/late_ok" ] || cp "$work/late_ok" "$tmp/reels/$slug/"
git -C "$tmp" add reels
git -C "$tmp" commit -qm "Reel $slug"
git -C "$tmp" push origin "HEAD:refs/heads/reel/$slug"
