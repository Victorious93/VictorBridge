idf_component_register(SRCS "vb_status.c" "vb_format.c"
                       INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_netif esp_wifi lwip esp_tinyusb iot_bridge
                       WHOLE_ARCHIVE)

# Start the status task after the upstream app_main has set up the bridge.
target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=app_main")
