/* VictorBridge VB1 status line formatter. Plain C, no ESP-IDF headers,
 * so the host tests can build it with a normal compiler. */
#pragma once

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Longest line this formatter writes, including "VB1 ", CRLF and the NUL. */
#define VB_LINE_MAX 256

typedef struct {
    const char *usb_ncm;  /* "up", "down" or "unknown" */
    const char *wifi_sta; /* "up" (connected with IP), "no_ip", "down" or "unknown" */
    const char *nat;      /* "on", "off" or "unknown" */
} vb_links_t;

/* Writes: VB1 {"version":1,"board":"esp32-s3","platform":"esp-idf","links":[...]}\r\n
 * Returns the length written (without NUL), or -1 if the buffer is too small. */
int vb_format_status(char *out, size_t out_size, const vb_links_t *links);

#ifdef __cplusplus
}
#endif
