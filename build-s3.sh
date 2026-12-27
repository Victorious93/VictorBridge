#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v idf.py >/dev/null || { echo 'Activate ESP-IDF first' >&2; exit 1; }
rev=32c8d80bdbb4e8699269086775d8358c80f574cc
mkdir -p .build
work=$(mktemp -d "$PWD/.build/s3.XXXXXXXX")
git init -q "$work"
git -C "$work" fetch --depth=1 https://github.com/espressif/esp-iot-bridge.git "$rev"
git -C "$work" checkout -q --detach FETCH_HEAD
cd "$work/examples/wireless_nic"
# Keep the upstream example isolated. Disable network provisioning and info logs.
sed -i '/^CONFIG_BRIDGE_/d; /^CONFIG_ESP_INT_WDT=/d; /^CONFIG_ESP_TASK_WDT_INIT=/d; /^CONFIG_ESP_SYSTEM_MEMPROT_FEATURE=/d' sdkconfig.defaults
cat >> sdkconfig.defaults <<'CFG'

CONFIG_BRIDGE_ENABLE=y
CONFIG_BRIDGE_ETHERNET_NETIF_ENABLE=n
CONFIG_BRIDGE_EXTERNAL_NETIF_STATION=y
CONFIG_BRIDGE_DATA_FORWARDING_NETIF_SOFTAP=n
CONFIG_BRIDGE_DATA_FORWARDING_NETIF_USB=y
CONFIG_APP_BRIDGE_USE_WEB_SERVER=n
CONFIG_APP_BRIDGE_USE_WIFI_PROVISIONING_OVER_BLE=n
CONFIG_LOG_DEFAULT_LEVEL_WARN=y
CONFIG_LOG_MAXIMUM_EQUALS_DEFAULT=y
CFG
idf.py set-target esp32s3
for key in BRIDGE_EXTERNAL_NETIF_STATION BRIDGE_DATA_FORWARDING_NETIF_USB LWIP_IPV4_NAPT TINYUSB_NET_ENABLED LOG_DEFAULT_LEVEL_WARN; do
    grep -qx "CONFIG_$key=y" sdkconfig || { echo "Missing $key" >&2; exit 1; }
done
if grep -Eq '^CONFIG_(APP_BRIDGE_USE_WEB_SERVER|BRIDGE_DATA_FORWARDING_NETIF_SOFTAP)=y' sdkconfig; then exit 1; fi
idf.py build
echo "Experimental build directory: $PWD"
