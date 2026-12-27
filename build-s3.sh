#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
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
# esp_tinyusb 3.x dropped CONFIG_TINYUSB_NET_ENABLED and CONFIG_TINYUSB_NET_ECM.
# Map the old "USB network on" setting to the TINYUSB_NET_MODE choice.
# esp_tinyusb 3.0.1 builds its network wrapper (tinyusb_net.c) only for NCM,
# and the bridge USB driver uses that wrapper, so select NCM. ECM/RNDIS fails
# to link with undefined tinyusb_net_init and tud_network_recv_cb.
cat >> sdkconfig.defaults.esp32s3 <<'CFG'

# VictorBridge: map legacy TinyUSB USB network settings to esp_tinyusb 3.x.
CONFIG_TINYUSB_NET_MODE_NCM=y
CFG
# VB-06: add the VictorBridge VB1 status component to the upstream example.
# It answers "VB1 status" on the serial console. WHOLE_ARCHIVE and the
# --wrap=app_main link option in the component make it start after app_main.
mkdir -p components
cp -R "$root/firmware/s3/components/vb_status" components/
grep -q 'vb_status' main/CMakeLists.txt || sed -i 's|^idf_component_register(SRC_DIRS "."|idf_component_register(SRCS "app_main.c" REQUIRES vb_status|' main/CMakeLists.txt
grep -q 'REQUIRES vb_status' main/CMakeLists.txt || { echo 'Could not add vb_status to main' >&2; exit 1; }
idf.py set-target esp32s3
for key in BRIDGE_EXTERNAL_NETIF_STATION BRIDGE_DATA_FORWARDING_NETIF_USB LWIP_IPV4_NAPT LOG_DEFAULT_LEVEL_WARN; do
    grep -qx "CONFIG_$key=y" sdkconfig || { echo "Missing $key" >&2; exit 1; }
done
# USB network interface: accept the legacy flag on esp_tinyusb 2.x, otherwise
# require the 3.x NCM mode and refuse a disabled or ECM/RNDIS driver.
if ! grep -qx 'CONFIG_TINYUSB_NET_ENABLED=y' sdkconfig; then
    grep -qx 'CONFIG_TINYUSB_NET_MODE_NCM=y' sdkconfig || { echo 'Missing TINYUSB_NET_ENABLED or TINYUSB_NET_MODE_NCM' >&2; exit 1; }
    if grep -Eq '^CONFIG_TINYUSB_NET_MODE_(NONE|ECM_RNDIS)=y' sdkconfig; then echo 'USB network mode is not NCM' >&2; exit 1; fi
fi
if grep -Eq '^CONFIG_(APP_BRIDGE_USE_WEB_SERVER|BRIDGE_DATA_FORWARDING_NETIF_SOFTAP)=y' sdkconfig; then exit 1; fi
idf.py build
# Confirm the status component was compiled into this build.
test -f build/esp-idf/vb_status/libvb_status.a || { echo 'vb_status component was not built' >&2; exit 1; }
echo "Resolved component versions:"
if [ -f dependencies.lock ]; then
    grep -E '^  [A-Za-z0-9_/.-]+:$|^    version:' dependencies.lock || true
fi
idf.py --version || true
echo "Experimental build directory: $PWD"
