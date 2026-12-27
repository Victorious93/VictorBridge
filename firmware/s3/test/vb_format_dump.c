/* Host test helper: prints VB1 lines made by the firmware formatter.
 * Usage: vb_format_dump USB_STATE WIFI_STATE NAT_STATE [BUFFER_SIZE] */
#include <stdio.h>
#include <stdlib.h>

#include "vb_format.h"

int main(int argc, char **argv)
{
    if (argc < 4) {
        fprintf(stderr, "usage: %s usb wifi nat [size]\n", argv[0]);
        return 2;
    }
    vb_links_t links = { argv[1], argv[2], argv[3] };
    size_t size = argc > 4 ? (size_t)atoi(argv[4]) : VB_LINE_MAX;
    char big[VB_LINE_MAX];
    char *out = big;

    if (size > sizeof(big)) {
        size = sizeof(big);
    }
    int n = vb_format_status(out, size, &links);
    if (n < 0) {
        printf("ERROR\n");
        return 1;
    }
    fwrite(out, 1, (size_t)n, stdout);
    return 0;
}
