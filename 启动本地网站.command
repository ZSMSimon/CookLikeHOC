#!/bin/zsh
# AllSites · 菜谱文档预览。关闭终端或按 Control+C 停止本次启动的服务。
set -eu
cd -- "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
runner="$HOME/Development/Github/AllSites/local_sites.py"
[[ -r "$runner" ]] || { echo "找不到 AllSites 本地启动器 $runner"; exit 1; }
exec python3 -I "$runner" run cookbook
