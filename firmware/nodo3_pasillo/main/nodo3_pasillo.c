/*
 * ============================================================================
 *  Sistema Autonomo de Monitoreo Atmosferico y Seguridad Diferenciada
 *  Recintos industriales de combustion limpia (Gas Natural CH4 / GLP)
 * ----------------------------------------------------------------------------
 *  NODO 3 - PASILLO DE OPERARIOS Y BALIZA DE EVACUACION
 *  Placa: ESP32-C6  |  Stack: ESP-IDF + OpenThread + CoAP (UDP/IPv6) + CBOR
 * ----------------------------------------------------------------------------
 *  Funcion:
 *    - Mide CO en la zona respirable del pasillo con un MQ-7 (analogico, ADC).
 *    - Expone el recurso de actuacion  /act/alarm (PUT CON idempotente).
 *    - Controla la baliza de evacuacion: buzzer activo + LED de alto brillo.
 *    - Opera ademas como Router Thread de respaldo de la malla.
 *
 *  La baliza se activa cuando:
 *    - La central ordena /act/alarm (por fuga de gas en Nodo 1 o CO en Nodo 2).
 *    - O localmente, si el CO en el pasillo supera el umbral critico.
 *
 *  MAPA DE PINES (segun especificacion del proyecto):
 *    - MQ-7  AO  -> GPIO3  (ADC1_CH3)   [salida 5V por divisor 10k+15k -> <=3.0V]
 *    - Buzzer    -> GPIO10 (disparo en HIGH)
 *    - Baliza LED-> GPIO11 (disparo en HIGH, con resistencia 330 ohm)
 * ============================================================================
 */

#include <math.h>
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <inttypes.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_err.h"
#include "esp_idf_version.h"
#include "esp_event.h"
#include "nvs_flash.h"

#include "driver/gpio.h"
#include "driver/ledc.h"   /* PWM para el buzzer PASIVO (genera el tono) */
#include "driver/uart.h"
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 3, 0)
#include "driver/uart_vfs.h"
#else
#include "esp_vfs_dev.h"
#endif
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"

/* ----- Stack Thread + CoAP (ESP-IDF / OpenThread) ----- */
#include "esp_openthread.h"
#include "esp_openthread_cli.h"
#include "esp_openthread_types.h"
#include "esp_openthread_netif_glue.h"
#include "esp_vfs_eventfd.h"
#include "esp_netif.h"
#include "openthread/thread.h"
#include "openthread/coap.h"
#include "openthread/ip6.h"
#include "openthread/instance.h"
#include "openthread/tasklet.h"
#include "openthread/dataset.h"
#include "openthread/platform/radio.h"

/* ----- Serializacion CBOR (componente espressif/cbor = TinyCBOR) ----- */
#include "cbor.h"

/* ----- Alerta de emergencia entre nodos por la malla (P2P, firmware/common) ----- */
#include "mesh_alerta.h"

/* Dataset local compartido con la central. Nunca versionar secret_dataset.h.
 * La plantilla .example no contiene una red ni una clave utilizables. */
#if __has_include("secret_dataset.h")
#include "secret_dataset.h"
_Static_assert(sizeof(kDatasetTlvs) > 0,
               "secret_dataset.h: el dataset Thread no puede estar vacio");
_Static_assert(sizeof(kDatasetTlvs) <= sizeof(((otOperationalDatasetTlvs *)0)->mTlvs),
               "secret_dataset.h: el dataset excede la capacidad TLV de OpenThread");
#else
#error "Falta main/secret_dataset.h: genere el dataset local de la misma malla que la central"
#endif

#ifndef CONFIG_OPENTHREAD_CLI
#error "Active CONFIG_OPENTHREAD_CLI=y y regenere sdkconfig antes de compilar"
#endif

static const char *TAG = "nodo3_pasillo";

/* ----------------------------------------------------------------------------
 *  Macros de configuracion por defecto de OpenThread (ver nota en Nodo 1).
 * ------------------------------------------------------------------------- */
#ifndef ESP_OPENTHREAD_DEFAULT_RADIO_CONFIG
#define ESP_OPENTHREAD_DEFAULT_RADIO_CONFIG()                    \
    {                                                            \
        .radio_mode = RADIO_MODE_NATIVE,                         \
    }
#endif
#ifndef ESP_OPENTHREAD_DEFAULT_HOST_CONFIG
#define ESP_OPENTHREAD_DEFAULT_HOST_CONFIG()                     \
    {                                                            \
        .host_connection_mode = HOST_CONNECTION_MODE_NONE,       \
    }
#endif
#ifndef ESP_OPENTHREAD_DEFAULT_PORT_CONFIG
#define ESP_OPENTHREAD_DEFAULT_PORT_CONFIG()                     \
    {                                                            \
        .storage_partition_name = "nvs",                         \
        .netif_queue_size = 10,                                  \
        .task_queue_size = 10,                                   \
    }
#endif

/* ============================================================================
 *  CONFIGURACION DE HARDWARE Y UMBRALES
 * ========================================================================== */

/* --- Pines --- */
#define MQ7_ADC_GPIO            3          /* GPIO3 = ADC1_CH3 (AO del MQ-7)      */
#define MQ7_ADC_CHANNEL         ADC_CHANNEL_3
#define BUZZER_GPIO             10         /* GPIO10 -> buzzer PASIVO (via PWM/LEDC) */
#define BALIZA_LED_GPIO         11         /* GPIO11 -> LED baliza  (HIGH = ON)   */

#define ACT_ON                  1          /* nivel para activar el LED (HIGH)    */
#define ACT_OFF                 0          /* nivel para desactivar el LED (LOW)  */

/* --- Buzzer PASIVO (AC1205G): requiere senal oscilante, no HIGH fijo. Se
 * genera un tono con el periferico LEDC (PWM). "Encender" = arrancar el PWM a
 * ~50 % de duty en la frecuencia de resonancia; "apagar" = duty 0 (silencio). */
#define BUZZER_LEDC_TIMER       LEDC_TIMER_0
#define BUZZER_LEDC_CHANNEL     LEDC_CHANNEL_0
#define BUZZER_LEDC_MODE        LEDC_LOW_SPEED_MODE
#define BUZZER_FREQ_HZ          2700       /* resonancia tipica de estos buzzers  */
#define BUZZER_DUTY_RES         LEDC_TIMER_10_BIT   /* 0..1023                     */
#define BUZZER_DUTY_ON          512        /* ~50 % de 1023 = onda cuadrada audible */
#define BUZZER_DUTY_OFF         0          /* silencio                            */

/* --- Umbrales de CO en el pasillo (zona respirable).
 *  co_pct: indice normalizado 0..100. Se calibra en campo.                      --- */
#define UMBRAL_CO_ALARMA        45.0f      /* dispara baliza local                */
#define UMBRAL_CO_APAGADO       30.0f      /* histeresis de apagado               */

/* --- Telemetria --- */
#define PERIODO_MUESTREO_MS     1000
#define PERIODO_LATIDO_MS       30000
#define MAX_AGE_SEG             60
#define VENTANA_FILTRO          8

/* --- Plausibilidad del ADC (igual que N1/N2) ---
 * Linea base del MQ-7 en aire limpio (~37-43 mV medidos en banco). Con el
 * pull-down interno activo en el pin (ver adc_init), un sensor REALMENTE
 * desconectado cae a ~0 mV; 30 mV distingue bien ambos casos sin marcar falsa
 * falla por la baja tension de reposo. Un pico aislado NO marca falla: se
 * exigen FALLA_LECTURAS_MIN lecturas malas seguidas (antirrebote). */
#define MV_MIN_VALIDO           30
#define MV_MAX_VALIDO           3150
#define FALLA_LECTURAS_MIN      3

/* --- Patron de parpadeo de la baliza (ms). Ritmo rapido de emergencia. --- */
#define BALIZA_PARPADEO_MS      150

/* ============================================================================
 *  ESTADO GLOBAL
 * ========================================================================== */
typedef enum {
    ALARMA_OFF = 0,
    ALARMA_ON  = 1,
} estado_alarma_t;

static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t         s_adc_cali   = NULL;
static bool                      s_adc_cali_ok = false;

/* Diagnostico de la muestra actual en el GPIO ADC, despues del divisor.
 * -1 = no disponible. q: 0=valida, 1=lectura, 2=conversion/calibracion,
 * 3=nivel bajo, 4=nivel alto, 5=sin primera muestra. Durante un fallo c
 * conserva el ultimo indice valido: no representa una lectura nueva. */
static volatile int              s_adc_raw = -1;
static volatile int              s_adc_mv = -1;
static volatile int              s_adc_causa = 5;

static float   s_ventana[VENTANA_FILTRO] = {0};
static int     s_ventana_idx = 0;
static bool    s_ventana_llena = false;

static volatile float s_co_pct = 0.0f;
static volatile bool  s_sensor_falla = false;
static int            s_cuenta_implausible = 0;   /* lecturas malas seguidas */
static volatile estado_alarma_t s_estado = ALARMA_OFF;

/* La alarma puede venir de TRES fuentes independientes; la baliza se enciende
 * si CUALQUIERA esta activa (OR de seguridad):
 *   - remota: ordenada por la central (PUT /act/alarm).
 *   - local:  CO alto o falla de sonda en este mismo pasillo.
 *   - malla:  otro nodo anuncio una emergencia por la malla (P2P), p. ej. CO en
 *             el Nodo 2 o gas en el Nodo 1. Permite coordinacion entre zonas
 *             AUNQUE la central este apagada. Se evalua por frescura en
 *             aplicar_logica_local(), via mesh_alerta_activa(). */
static volatile bool s_alarma_remota = false;   /* ordenada por la central      */
static volatile bool s_alarma_local  = false;   /* por CO alto en este pasillo  */
static volatile bool s_alarma_malla  = false;   /* anuncio de otro nodo (P2P)   */

static otCoapResource s_recurso_alarm;   /* /act/alarm */
static otCoapResource s_recurso_env;     /* /env/air   */

/* ============================================================================
 *  CONTROL DE LA BALIZA (buzzer + LED)
 * ========================================================================== */
static void baliza_salida(bool encendida)
{
    /* LED: encendido/apagado simple por GPIO. */
    gpio_set_level(BALIZA_LED_GPIO, encendida ? ACT_ON : ACT_OFF);
    /* Buzzer PASIVO: se alimenta con el tono PWM (duty) o se silencia (duty 0). */
    ledc_set_duty(BUZZER_LEDC_MODE, BUZZER_LEDC_CHANNEL,
                  encendida ? BUZZER_DUTY_ON : BUZZER_DUTY_OFF);
    ledc_update_duty(BUZZER_LEDC_MODE, BUZZER_LEDC_CHANNEL);
}

static void actuadores_init(void)
{
    /* LED de la baliza como salida digital. */
    gpio_config_t io = {
        .pin_bit_mask = (1ULL << BALIZA_LED_GPIO),
        .mode         = GPIO_MODE_OUTPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io));

    /* Buzzer PASIVO: temporizador + canal LEDC para generar el tono. */
    ledc_timer_config_t t = {
        .speed_mode      = BUZZER_LEDC_MODE,
        .timer_num       = BUZZER_LEDC_TIMER,
        .duty_resolution = BUZZER_DUTY_RES,
        .freq_hz         = BUZZER_FREQ_HZ,
        .clk_cfg         = LEDC_AUTO_CLK,
    };
    ESP_ERROR_CHECK(ledc_timer_config(&t));
    ledc_channel_config_t c = {
        .speed_mode = BUZZER_LEDC_MODE,
        .channel    = BUZZER_LEDC_CHANNEL,
        .timer_sel  = BUZZER_LEDC_TIMER,
        .intr_type  = LEDC_INTR_DISABLE,
        .gpio_num   = BUZZER_GPIO,
        .duty       = BUZZER_DUTY_OFF,   /* arranca en silencio */
        .hpoint     = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&c));

    baliza_salida(false);   /* arranque: baliza apagada (LED off + buzzer en silencio) */
}

/* Recalcula el estado de la alarma a partir de las tres fuentes (OR). */
static void actualizar_estado_alarma(void)
{
    estado_alarma_t nuevo =
        (s_alarma_remota || s_alarma_local || s_alarma_malla) ? ALARMA_ON : ALARMA_OFF;
    if (nuevo != s_estado) {
        s_estado = nuevo;
        if (nuevo == ALARMA_ON) {
            ESP_LOGW(TAG, "BALIZA ACTIVADA (remota=%d local=%d malla=%d)",
                     s_alarma_remota, s_alarma_local, s_alarma_malla);
        } else {
            ESP_LOGI(TAG, "Baliza apagada (sin condicion de alarma)");
            baliza_salida(false);
        }
    }
}

/* ============================================================================
 *  LECTURA DEL SENSOR MQ-7 (ADC + filtro + plausibilidad)
 * ========================================================================== */
static void adc_init(void)
{
    /* Pull-down interno en el pin del ADC (GPIO3 = AO del MQ-7).
     * Con la sonda conectada, su etapa de salida domina y el pull-down (~45 kOhm)
     * no afecta la lectura. Pero si el MQ-7 se DESCONECTA o el cable AO se suelta,
     * el pin dejaria de estar flotante: el pull-down lo lleva a ~0 mV de forma
     * fiable, por debajo de MV_MIN_VALIDO (30 mV). Asi "sensor ausente" se detecta
     * igual que en el Nodo 1 y dispara la alarma local por precaucion (fail-safe).
     * Debe configurarse ANTES de inicializar el ADC sobre este pin. */
    gpio_set_pull_mode(MQ7_ADC_GPIO, GPIO_PULLDOWN_ONLY);

    adc_oneshot_unit_init_cfg_t unit_cfg = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit_cfg, &s_adc_handle));

    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten    = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc_handle, MQ7_ADC_CHANNEL, &chan_cfg));

    adc_cali_curve_fitting_config_t cali_cfg = {
        .unit_id  = ADC_UNIT_1,
        .chan     = MQ7_ADC_CHANNEL,
        .atten    = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_cali_create_scheme_curve_fitting(&cali_cfg, &s_adc_cali) == ESP_OK) {
        s_adc_cali_ok = true;
    } else {
        ESP_LOGW(TAG, "Calibracion ADC no disponible: no se confunden cuentas con mV");
    }
}

static float filtro_media_movil(float muestra)
{
    s_ventana[s_ventana_idx] = muestra;
    s_ventana_idx = (s_ventana_idx + 1) % VENTANA_FILTRO;
    if (s_ventana_idx == 0) s_ventana_llena = true;
    int n = s_ventana_llena ? VENTANA_FILTRO : s_ventana_idx;
    if (n == 0) return muestra;
    float acc = 0.0f;
    for (int i = 0; i < n; i++) acc += s_ventana[i];
    return acc / n;
}

static float leer_co(void)
{
    int raw = 0;
    s_adc_raw = -1;
    s_adc_mv = -1;
    if (adc_oneshot_read(s_adc_handle, MQ7_ADC_CHANNEL, &raw) != ESP_OK) {
        s_adc_causa = 1;
        if (s_cuenta_implausible < FALLA_LECTURAS_MIN) s_cuenta_implausible++;
        if (s_cuenta_implausible >= FALLA_LECTURAS_MIN) s_sensor_falla = true;
        return s_co_pct;
    }
    s_adc_raw = raw;
    int mv = -1;
    if (!s_adc_cali_ok ||
        adc_cali_raw_to_voltage(s_adc_cali, raw, &mv) != ESP_OK) {
        s_adc_causa = 2;
        if (s_cuenta_implausible < FALLA_LECTURAS_MIN) s_cuenta_implausible++;
        if (s_cuenta_implausible >= FALLA_LECTURAS_MIN) s_sensor_falla = true;
        return s_co_pct;
    }
    s_adc_mv = mv;

    /* Un pico aislado NO marca falla: se exigen FALLA_LECTURAS_MIN seguidas. */
    if (mv < MV_MIN_VALIDO || mv > MV_MAX_VALIDO) {
        s_adc_causa = mv < MV_MIN_VALIDO ? 3 : 4;
        if (s_cuenta_implausible < FALLA_LECTURAS_MIN) s_cuenta_implausible++;
        if (s_cuenta_implausible >= FALLA_LECTURAS_MIN) {
            if (!s_sensor_falla) {
                ESP_LOGW(TAG, "MQ-7 implausible (%d mV, raw=%d, q=%d) x%d; revisar alimentacion/señal",
                         mv, raw, s_adc_causa, s_cuenta_implausible);
            }
            s_sensor_falla = true;
        }
        return s_co_pct;
    }

    /* Lectura valida: reiniciar el contador y limpiar la falla. */
    s_cuenta_implausible = 0;
    s_sensor_falla = false;
    s_adc_causa = 0;

    float pct = (mv / 3000.0f) * 100.0f;
    if (pct < 0.0f) pct = 0.0f;
    if (pct > 100.0f) pct = 100.0f;
    return filtro_media_movil(pct);
}

/* ============================================================================
 *  LOGICA LOCAL (autonomia - RF-07): CO alto en el pasillo dispara la baliza.
 * ========================================================================== */
static void aplicar_logica_local(void)
{
    if (s_sensor_falla) {
        /* Sonda en falla -> activar alarma local por precaucion. */
        s_alarma_local = true;
    } else if (s_co_pct >= UMBRAL_CO_ALARMA) {
        s_alarma_local = true;
    } else if (s_co_pct <= UMBRAL_CO_APAGADO) {
        s_alarma_local = false;   /* histeresis */
    }
    /* Tercera fuente: alerta de otro nodo por la malla (P2P). Se enciende por
     * frescura (un anuncio reciente) y expira sola cuando dejan de llegar
     * anuncios (MESH_ALERTA_TTL_MS), sin necesidad de un "ya paso" explicito.
     * Cualquier tipo de emergencia de zona evacua el pasillo (filtro 0). */
    s_alarma_malla = mesh_alerta_activa(0);
    actualizar_estado_alarma();
}

/* ============================================================================
 *  SERIALIZACION CBOR DE /env/air  (payload < 52 bytes)
 *    "t": tipo de nodo (3 = pasillo)
 *    "c": indice de CO 0..100
 *    "a": estado baliza (0 off, 1 on)
 *    "f": flag de falla de sonda (0/1)
 *    "m", "r", "q": milivoltios, cuentas ADC y causa de muestra
 *    "l", "R": alarma local y remota; a es su combinacion OR
 * ========================================================================== */
static int construir_cbor_env(uint8_t *buf, size_t buf_len)
{
    CborEncoder enc, mapa;
    cbor_encoder_init(&enc, buf, buf_len, 0);
    cbor_encoder_create_map(&enc, &mapa, 9);

    cbor_encode_text_stringz(&mapa, "t");
    cbor_encode_uint(&mapa, 3);

    cbor_encode_text_stringz(&mapa, "c");
    cbor_encode_uint(&mapa, (uint64_t)(s_co_pct + 0.5f));

    cbor_encode_text_stringz(&mapa, "a");
    cbor_encode_uint(&mapa, (uint64_t)s_estado);

    cbor_encode_text_stringz(&mapa, "f");
    cbor_encode_uint(&mapa, s_sensor_falla ? 1 : 0);

    cbor_encode_text_stringz(&mapa, "m");
    cbor_encode_int(&mapa, s_adc_mv);
    cbor_encode_text_stringz(&mapa, "r");
    cbor_encode_int(&mapa, s_adc_raw);
    cbor_encode_text_stringz(&mapa, "q");
    cbor_encode_uint(&mapa, s_adc_causa);
    cbor_encode_text_stringz(&mapa, "l");
    cbor_encode_uint(&mapa, s_alarma_local ? 1 : 0);
    cbor_encode_text_stringz(&mapa, "R");
    cbor_encode_uint(&mapa, s_alarma_remota ? 1 : 0);

    if (cbor_encoder_close_container(&enc, &mapa) != CborNoError) return -1;
    if (cbor_encoder_get_extra_bytes_needed(&enc) != 0) return -1;
    size_t encoded_len = cbor_encoder_get_buffer_size(&enc, buf);
    return encoded_len <= buf_len ? (int)encoded_len : -1;
}

/* ============================================================================
 *  RECURSO CoAP  /env/air  (GET -> telemetria CBOR)
 * ========================================================================== */
static void env_air_handler(void *ctx, otMessage *msg, const otMessageInfo *info)
{
    (void)ctx;
    otInstance *ot = esp_openthread_get_instance();
    if (otCoapMessageGetCode(msg) != OT_COAP_CODE_GET) return;

    uint8_t payload[52];
    int len = construir_cbor_env(payload, sizeof(payload));
    if (len < 0) {
        ESP_LOGE(TAG, "Telemetria CBOR no cabe en el buffer; no se envia truncada");
        return;
    }

    otMessage *resp = otCoapNewMessage(ot, NULL);
    if (resp == NULL) return;

    otCoapMessageInitResponse(resp, msg, OT_COAP_TYPE_ACKNOWLEDGMENT, OT_COAP_CODE_CONTENT);
    otCoapMessageSetToken(resp, otCoapMessageGetToken(msg), otCoapMessageGetTokenLength(msg));
    otCoapMessageAppendMaxAgeOption(resp, MAX_AGE_SEG);
    otCoapMessageAppendContentFormatOption(resp, OT_COAP_OPTION_CONTENT_FORMAT_CBOR);
    otCoapMessageSetPayloadMarker(resp);
    otMessageAppend(resp, payload, len);

    if (otCoapSendResponse(ot, resp, info) != OT_ERROR_NONE) {
        otMessageFree(resp);
        ESP_LOGW(TAG, "Error enviando /env/air");
    }
}

/* ============================================================================
 *  RECURSO CoAP  /act/alarm  (PUT CON idempotente)
 *  Payload CBOR: entero  1 = activar baliza , 0 = desactivar (orden de central)
 *  Nota: si hay CO alto local, la baliza seguira activa aunque la central
 *        ordene apagar (la condicion local manda para proteger al personal).
 * ========================================================================== */
static void act_alarm_handler(void *ctx, otMessage *msg, const otMessageInfo *info)
{
    (void)ctx;
    otInstance *ot = esp_openthread_get_instance();

    if (otCoapMessageGetCode(msg) != OT_COAP_CODE_PUT) {
        otMessage *r = otCoapNewMessage(ot, NULL);
        if (r) {
            otCoapMessageInitResponse(r, msg, OT_COAP_TYPE_ACKNOWLEDGMENT,
                                      OT_COAP_CODE_METHOD_NOT_ALLOWED);
            if (otCoapSendResponse(ot, r, info) != OT_ERROR_NONE) otMessageFree(r);
        }
        return;
    }

    uint16_t off = otMessageGetOffset(msg);
    uint16_t len = otMessageGetLength(msg) - off;
    uint8_t  payload[16] = {0};
    if (len > sizeof(payload)) len = sizeof(payload);
    otMessageRead(msg, off, payload, len);

    int activar = -1;
    if (len > 0) {
        CborParser p; CborValue v;
        if (cbor_parser_init(payload, len, 0, &p, &v) == CborNoError &&
            cbor_value_is_integer(&v)) {
            int val = 0;
            cbor_value_get_int(&v, &val);
            activar = (val != 0) ? 1 : 0;
        }
    }

    otCoapCode resp_code = OT_COAP_CODE_CHANGED;   /* 2.04 */
    if (activar == 1) {
        s_alarma_remota = true;    /* idempotente */
    } else if (activar == 0) {
        s_alarma_remota = false;   /* la central cancela; la local puede seguir */
    } else {
        resp_code = OT_COAP_CODE_BAD_REQUEST;
    }
    actualizar_estado_alarma();

    if (otCoapMessageGetType(msg) == OT_COAP_TYPE_CONFIRMABLE) {
        otMessage *resp = otCoapNewMessage(ot, NULL);
        if (resp) {
            otCoapMessageInitResponse(resp, msg, OT_COAP_TYPE_ACKNOWLEDGMENT, resp_code);
            otCoapMessageSetToken(resp, otCoapMessageGetToken(msg),
                                  otCoapMessageGetTokenLength(msg));
            if (otCoapSendResponse(ot, resp, info) != OT_ERROR_NONE) otMessageFree(resp);
        }
    }
}

/* ============================================================================
 *  REGISTRO DE RECURSOS CoAP
 * ========================================================================== */
static void coap_init_recursos(void)
{
    otInstance *ot = esp_openthread_get_instance();
    ESP_ERROR_CHECK(otCoapStart(ot, OT_DEFAULT_COAP_PORT) == OT_ERROR_NONE
                    ? ESP_OK : ESP_FAIL);

    s_recurso_env.mUriPath = "env/air";
    s_recurso_env.mHandler = env_air_handler;
    s_recurso_env.mContext = NULL;
    s_recurso_env.mNext    = NULL;
    otCoapAddResource(ot, &s_recurso_env);

    s_recurso_alarm.mUriPath = "act/alarm";
    s_recurso_alarm.mHandler = act_alarm_handler;
    s_recurso_alarm.mContext = NULL;
    s_recurso_alarm.mNext    = NULL;
    otCoapAddResource(ot, &s_recurso_alarm);

    /* Malla P2P: suscribe al multicast y escucha /alerta de los demas nodos.
     * El Nodo 3 es RECEPTOR: evacua el pasillo ante una emergencia en otra zona
     * aunque la central este apagada. */
    mesh_alerta_init(3);

    ESP_LOGI(TAG, "Recursos CoAP registrados: /env/air  /act/alarm  /alerta(P2P)");
}

/* ============================================================================
 *  TAREA DE LA BALIZA (parpadeo mientras la alarma este activa)
 * ========================================================================== */
static void tarea_baliza(void *arg)
{
    (void)arg;
    bool on = false;
    while (1) {
        if (s_estado == ALARMA_ON) {
            on = !on;
            baliza_salida(on);
        } else {
            on = false;
            baliza_salida(false);
        }
        vTaskDelay(pdMS_TO_TICKS(BALIZA_PARPADEO_MS));
    }
}

/* ============================================================================
 *  TAREA DE MUESTREO Y TELEMETRIA
 * ========================================================================== */
static void tarea_sensor(void *arg)
{
    (void)arg;
    TickType_t ultimo_latido = xTaskGetTickCount();
    float co_prev = -1000.0f;

    while (1) {
        s_co_pct = leer_co();
        aplicar_logica_local();

        bool cambio    = (co_prev < -999.0f) || (fabsf(s_co_pct - co_prev) >= 2.0f);
        bool es_latido = (xTaskGetTickCount() - ultimo_latido)
                         >= pdMS_TO_TICKS(PERIODO_LATIDO_MS);

        if (cambio || es_latido || s_sensor_falla) {
            co_prev = s_co_pct;
            if (es_latido) ultimo_latido = xTaskGetTickCount();
            ESP_LOGI(TAG, "CO=%.1f%% baliza=%s (rem=%d loc=%d) falla=%d ADC=%d mV raw=%d q=%d",
                     s_co_pct, s_estado == ALARMA_ON ? "ON" : "OFF",
                     s_alarma_remota, s_alarma_local, s_sensor_falla,
                     s_adc_mv, s_adc_raw, s_adc_causa);
        }

        vTaskDelay(pdMS_TO_TICKS(PERIODO_MUESTREO_MS));
    }
}

/* ============================================================================
 *  ARRANQUE DE OPENTHREAD (dataset local, 0 dBm en banco)
 * ========================================================================== */
static void tarea_openthread(void *arg)
{
    (void)arg;

    esp_openthread_platform_config_t config = {
        .radio_config = ESP_OPENTHREAD_DEFAULT_RADIO_CONFIG(),
        .host_config  = ESP_OPENTHREAD_DEFAULT_HOST_CONFIG(),
        .port_config  = ESP_OPENTHREAD_DEFAULT_PORT_CONFIG(),
    };

    esp_vfs_eventfd_config_t eventfd_cfg = { .max_fds = 3 };
    ESP_ERROR_CHECK(esp_vfs_eventfd_register(&eventfd_cfg));

    ESP_ERROR_CHECK(esp_openthread_init(&config));

    esp_netif_config_t netif_cfg = ESP_NETIF_DEFAULT_OPENTHREAD();
    esp_netif_t *netif = esp_netif_new(&netif_cfg);
    assert(netif != NULL);
    ESP_ERROR_CHECK(esp_netif_attach(netif, esp_openthread_netif_glue_init(&config)));

    otInstance *ot = esp_openthread_get_instance();

    /* Aplicar el dataset privado comun; no se imprime ni se sustituye por
     * una red de respaldo si es invalido. La CLI queda disponible para diagnostico. */
    otOperationalDatasetTlvs ds;
    memset(&ds, 0, sizeof(ds));
    memcpy(ds.mTlvs, kDatasetTlvs, sizeof(kDatasetTlvs));
    ds.mLength = (uint8_t)sizeof(kDatasetTlvs);
    otError dataset_error = otDatasetSetActiveTlvs(ot, &ds);
    if (dataset_error != OT_ERROR_NONE) {
        ESP_LOGE(TAG, "Dataset local rechazado (error=%d): sin autojoin; revisar configuracion por CLI",
                 (int)dataset_error);
    }

    /* Nodo 3: potencia de banco conservada de integra/thread-mesh-central. */
    otPlatRadioSetTransmitPower(ot, 0);

    /* Interfaz IPv6 y CLI antes de iniciar Thread. */
    otIp6SetEnabled(ot, true);
    esp_openthread_cli_init();
    coap_init_recursos();

    /* UART0 con lectura bloqueante: evita que la consola vacia acapare CPU. */
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 1024, 0, 0, NULL, 0));
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 3, 0)
    uart_vfs_dev_use_driver(UART_NUM_0);
#else
    esp_vfs_dev_uart_use_driver(UART_NUM_0);
#endif
    esp_openthread_cli_create_task();

    /* Autojoin solamente con el dataset local aceptado. */
    if (dataset_error == OT_ERROR_NONE) {
        otError thread_error = otThreadSetEnabled(ot, true);
        if (thread_error != OT_ERROR_NONE) {
            ESP_LOGE(TAG, "No se pudo iniciar Thread (error=%d); CLI disponible",
                     (int)thread_error);
        }
    }

    esp_openthread_launch_mainloop();

    esp_netif_destroy(netif);
    esp_openthread_netif_glue_deinit();
    esp_openthread_deinit();
    vTaskDelete(NULL);
}

/* ============================================================================
 *  app_main
 * ========================================================================== */
void app_main(void)
{
    ESP_LOGI(TAG, "=== NODO 3 - Pasillo de Operarios y Baliza ===");
    ESP_LOGI(TAG, "Firmware SCI_DIAG_ADC_R2_THREAD; CO local ON=%.1f OFF=%.1f; ADC valido %d..%d mV; telemetria m/r/q/l/R",
             UMBRAL_CO_ALARMA, UMBRAL_CO_APAGADO, MV_MIN_VALIDO, MV_MAX_VALIDO);

    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    actuadores_init();   /* baliza apagada al arranque */
    adc_init();

    xTaskCreate(tarea_openthread, "openthread", 8192, NULL, 5, NULL);
    xTaskCreate(tarea_sensor, "sensor", 4096, NULL, 4, NULL);
    xTaskCreate(tarea_baliza, "baliza", 2048, NULL, 4, NULL);
}
