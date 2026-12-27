/*
 * VictorBridge VB1 status for the ESP32-S3 native firmware.
 *
 * Answers "VB1 status" on the serial console (UART0 by default, 115200 baud)
 * with one VB1 line. Read only: it never changes Wi-Fi, USB or NAT settings,
 * and it never prints network names, credentials, MAC addresses or IP addresses.
 *
 * build-s3.sh adds this component to the upstream wireless NIC example and
 * links it with --wrap=app_main, so the status task starts after app_main.
 */
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_netif.h"
#include "esp_netif_net_stack.h"
#include "esp_wifi.h"
#include "esp_bridge.h"
#include "lwip/netif.h"
#include "tusb.h"

#include "vb_format.h"

#define VB_CMD "VB1 status"
#define VB_CMD_MAX 64

static const char *usb_state(void)
{
    if (esp_bridge_get_usb_netif() == NULL) {
        return "unknown";
    }
    /* Mounted means a USB host has configured the device. */
    return tud_mounted() ? "up" : "down";
}

static const char *wifi_state(void)
{
    esp_netif_t *sta = esp_bridge_get_station_netif();
    wifi_ap_record_t ap;
    esp_netif_ip_info_t ip;

    if (sta == NULL) {
        return "unknown";
    }
    if (esp_wifi_sta_get_ap_info(&ap) != ESP_OK) {
        return "down";
    }
    if (esp_netif_get_ip_info(sta, &ip) != ESP_OK) {
        return "unknown";
    }
    return ip.ip.addr != 0 ? "up" : "no_ip";
}

static const char *nat_state(void)
{
#if CONFIG_LWIP_IPV4_NAPT
    esp_netif_t *usb = esp_bridge_get_usb_netif();
    struct netif *lwip_netif;

    if (usb == NULL) {
        return "unknown";
    }
    lwip_netif = (struct netif *)esp_netif_get_netif_impl(usb);
    if (lwip_netif == NULL) {
        return "unknown";
    }
    /* The bridge turns NAPT on for the USB netif when it creates it. */
    return lwip_netif->napt ? "on" : "off";
#else
    return "off";
#endif
}

static void reply_status(void)
{
    vb_links_t links = {
        .usb_ncm = usb_state(),
        .wifi_sta = wifi_state(),
        .nat = nat_state(),
    };
    char line[VB_LINE_MAX];
    int n = vb_format_status(line, sizeof(line), &links);

    if (n > 0) {
        /* One write keeps the line together. */
        fwrite(line, 1, (size_t)n, stdout);
        fflush(stdout);
    }
}

static void vb_status_task(void *arg)
{
    char cmd[VB_CMD_MAX];
    size_t len = 0;
    bool too_long = false;

    (void)arg;
    for (;;) {
        int c = getchar();
        if (c == EOF) {
            clearerr(stdin);
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }
        if (c == '\r' || c == '\n') {
            if (!too_long && len == strlen(VB_CMD) && memcmp(cmd, VB_CMD, len) == 0) {
                reply_status();
            }
            len = 0;
            too_long = false;
            continue;
        }
        if (len < sizeof(cmd)) {
            cmd[len++] = (char)c;
        } else {
            too_long = true;
        }
    }
}

void vb_status_start(void)
{
    xTaskCreate(vb_status_task, "vb_status", 4096, NULL, 5, NULL);
}

void __real_app_main(void);

void __wrap_app_main(void)
{
    __real_app_main();
    vb_status_start();
}
