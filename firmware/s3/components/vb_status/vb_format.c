#include "vb_format.h"

#include <stdio.h>

int vb_format_status(char *out, size_t out_size, const vb_links_t *links)
{
    int n = snprintf(out, out_size,
                     "VB1 {\"version\":1,\"board\":\"esp32-s3\",\"platform\":\"esp-idf\","
                     "\"links\":[[\"usb_ncm\",\"%s\",false],"
                     "[\"wifi_sta\",\"%s\",true],"
                     "[\"nat\",\"%s\",null]]}\r\n",
                     links->usb_ncm, links->wifi_sta, links->nat);
    if (n < 0 || (size_t)n >= out_size) {
        if (out_size > 0) {
            out[0] = '\0';
        }
        return -1;
    }
    return n;
}
