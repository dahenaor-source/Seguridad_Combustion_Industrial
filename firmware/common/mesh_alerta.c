/* ============================================================================
 *  mesh_alerta.c - Implementacion de la alerta P2P entre nodos (ver .h)
 * ========================================================================== */
#include "mesh_alerta.h"

#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_openthread.h"

#include "openthread/coap.h"
#include "openthread/ip6.h"
#include "openthread/message.h"
#include "openthread/thread.h"

#include "cbor.h"

static const char *TAG_MA = "mesh_alerta";

/* Grupo multicast realm-local "all Thread nodes": alcanza a todos los nodos de
 * la malla (no solo el enlace local). Es la forma sin-configuracion de avisar
 * a todos; los RLOC individuales cambian al reiniciar, el grupo no. */
#define MESH_ALERTA_MCAST "ff03::1"
#define MESH_ALERTA_URI   "alerta"

static uint8_t          s_nodo_propio   = 0;
static otCoapResource   s_recurso_alerta;

/* Estado de la ultima alerta FRESCA recibida (de otro nodo). */
static volatile uint32_t s_ult_tick     = 0;   /* tick de recepcion (0 = nunca) */
static volatile uint8_t  s_ult_tipo     = 0;
static volatile uint8_t  s_ult_origen   = 0;
static volatile bool     s_hubo_alerta  = false;

/* --------------------------------------------------------------------------
 *  Receptor: handler del recurso CoAP /alerta (PUT NON desde otro nodo).
 *  Payload CBOR: {"z": zona, "t": tipo, "n": nodo_origen}. Se ignora el propio.
 * ------------------------------------------------------------------------ */
static void alerta_handler(void *ctx, otMessage *msg, const otMessageInfo *info)
{
    (void)ctx;
    (void)info;
    if (otCoapMessageGetCode(msg) != OT_COAP_CODE_PUT) return;

    uint16_t off = otMessageGetOffset(msg);
    uint16_t len = otMessageGetLength(msg) - off;
    uint8_t  buf[32] = {0};
    if (len > sizeof(buf)) len = sizeof(buf);
    otMessageRead(msg, off, buf, len);

    int zona = -1, tipo = -1, origen = -1;
    CborParser p; CborValue it, mapa;
    if (cbor_parser_init(buf, len, 0, &p, &it) != CborNoError) return;
    if (!cbor_value_is_map(&it)) return;
    if (cbor_value_enter_container(&it, &mapa) != CborNoError) return;

    while (!cbor_value_at_end(&mapa)) {
        if (!cbor_value_is_text_string(&mapa)) break;
        char clave[4] = {0};
        size_t kl = sizeof(clave) - 1;
        if (cbor_value_copy_text_string(&mapa, clave, &kl, &mapa) != CborNoError) break;
        if (!cbor_value_is_integer(&mapa)) break;
        int val = 0;
        cbor_value_get_int(&mapa, &val);
        if      (strcmp(clave, "z") == 0) zona = val;
        else if (strcmp(clave, "t") == 0) tipo = val;
        else if (strcmp(clave, "n") == 0) origen = val;
        if (cbor_value_advance(&mapa) != CborNoError) break;
    }

    /* Ignorar el eco de nuestros propios anuncios (multicast nos vuelve). */
    if (origen == s_nodo_propio || tipo < 0) return;

    s_ult_tipo    = (uint8_t)tipo;
    s_ult_origen  = (origen > 0) ? (uint8_t)origen : 0;
    s_ult_tick    = xTaskGetTickCount();
    s_hubo_alerta = true;
    ESP_LOGW(TAG_MA, "Alerta de malla recibida: zona=%d tipo=%d origen=nodo%d",
             zona, tipo, origen);
}

/* --------------------------------------------------------------------------
 *  Inicializacion: suscripcion multicast + registro del recurso receptor.
 * ------------------------------------------------------------------------ */
void mesh_alerta_init(uint8_t nodo_propio)
{
    s_nodo_propio = nodo_propio;
    otInstance *ot = esp_openthread_get_instance();

    otIp6Address grupo;
    if (otIp6AddressFromString(MESH_ALERTA_MCAST, &grupo) == OT_ERROR_NONE) {
        otError e = otIp6SubscribeMulticastAddress(ot, &grupo);
        if (e != OT_ERROR_NONE && e != OT_ERROR_ALREADY) {
            ESP_LOGW(TAG_MA, "No se pudo suscribir a %s (error=%d)",
                     MESH_ALERTA_MCAST, (int)e);
        }
    }

    s_recurso_alerta.mUriPath = MESH_ALERTA_URI;
    s_recurso_alerta.mHandler = alerta_handler;
    s_recurso_alerta.mContext = NULL;
    s_recurso_alerta.mNext    = NULL;
    otCoapAddResource(ot, &s_recurso_alerta);

    ESP_LOGI(TAG_MA, "Alerta P2P lista (nodo%d): escuchando /%s en %s",
             nodo_propio, MESH_ALERTA_URI, MESH_ALERTA_MCAST);
}

/* --------------------------------------------------------------------------
 *  Emisor: PUT NON confirmable a multicast con el CBOR de la emergencia.
 * ------------------------------------------------------------------------ */
void mesh_alerta_emitir(uint8_t zona, mesh_alerta_tipo_t tipo, uint8_t nodo_origen)
{
    otInstance *ot = esp_openthread_get_instance();

    uint8_t payload[24];
    CborEncoder enc, mapa;
    cbor_encoder_init(&enc, payload, sizeof(payload), 0);
    cbor_encoder_create_map(&enc, &mapa, 3);
    cbor_encode_text_stringz(&mapa, "z");
    cbor_encode_uint(&mapa, zona);
    cbor_encode_text_stringz(&mapa, "t");
    cbor_encode_uint(&mapa, (uint64_t)tipo);
    cbor_encode_text_stringz(&mapa, "n");
    cbor_encode_uint(&mapa, nodo_origen);
    if (cbor_encoder_close_container(&enc, &mapa) != CborNoError) return;
    size_t len = cbor_encoder_get_buffer_size(&enc, payload);

    otMessage *msg = otCoapNewMessage(ot, NULL);
    if (msg == NULL) {
        ESP_LOGW(TAG_MA, "Sin buffer para emitir alerta de malla");
        return;
    }
    /* NON confirmable: a multicast no esperamos ACK de varios receptores. */
    otCoapMessageInit(msg, OT_COAP_TYPE_NON_CONFIRMABLE, OT_COAP_CODE_PUT);
    otCoapMessageAppendUriPathOptions(msg, MESH_ALERTA_URI);
    otCoapMessageAppendContentFormatOption(msg, OT_COAP_OPTION_CONTENT_FORMAT_CBOR);
    otCoapMessageSetPayloadMarker(msg);
    otMessageAppend(msg, payload, len);

    otMessageInfo info;
    memset(&info, 0, sizeof(info));
    info.mPeerPort = OT_DEFAULT_COAP_PORT;
    if (otIp6AddressFromString(MESH_ALERTA_MCAST, &info.mPeerAddr) != OT_ERROR_NONE) {
        otMessageFree(msg);
        return;
    }

    /* Sin callback: es NON confirmable (fire-and-forget). */
    otError e = otCoapSendRequest(ot, msg, &info, NULL, NULL);
    if (e != OT_ERROR_NONE) {
        otMessageFree(msg);
        ESP_LOGW(TAG_MA, "Error emitiendo alerta de malla (error=%d)", (int)e);
    }
}

/* --------------------------------------------------------------------------
 *  Consulta de frescura (receptor): hay alerta valida si llego hace < TTL.
 * ------------------------------------------------------------------------ */
bool mesh_alerta_activa(mesh_alerta_tipo_t tipo_filtro)
{
    if (!s_hubo_alerta) return false;
    uint32_t edad_ms = (xTaskGetTickCount() - s_ult_tick) * portTICK_PERIOD_MS;
    if (edad_ms >= MESH_ALERTA_TTL_MS) return false;
    if (tipo_filtro != 0 && s_ult_tipo != (uint8_t)tipo_filtro) return false;
    return true;
}

uint8_t mesh_alerta_ultimo_origen(void)
{
    return mesh_alerta_activa(0) ? s_ult_origen : 0;
}
