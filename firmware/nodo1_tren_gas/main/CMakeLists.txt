# Componente principal del Nodo 1.
# Incluye el modulo compartido de alerta P2P entre nodos (firmware/common).
idf_component_register(
    SRCS
        "nodo1_tren_gas.c"
        "../../common/mesh_alerta.c"
    INCLUDE_DIRS
        "."
        "../../common"
    REQUIRES
        driver
        esp_adc
        nvs_flash
        openthread
        esp_netif
        esp_event
        vfs
)
