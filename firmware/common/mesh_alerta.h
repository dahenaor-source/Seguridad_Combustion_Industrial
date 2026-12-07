/* ============================================================================
 *  mesh_alerta.h - Alerta de emergencia entre nodos por la malla Thread (P2P)
 * ----------------------------------------------------------------------------
 *  Complementa (NO sustituye) la coordinacion por la central. Cuando un nodo
 *  entra en emergencia local, EMITE un anuncio CoAP por multicast realm-local
 *  (ff03::1, all-nodes de la malla). Los demas nodos ESCUCHAN ese anuncio y
 *  cada uno decide por si mismo que hacer. No es una orden: es un aviso.
 *
 *  Diseno (ver docs/DISENO_MALLA_P2P.md):
 *    - Anuncio, no mando: el emisor avisa "tengo emergencia"; el receptor decide.
 *    - Fuente ADICIONAL del OR de seguridad: salida = local || remota || malla.
 *      Nunca reemplaza la orden de la central; es una fuente mas.
 *    - Solo enciende: la alerta de malla ACTIVA. Su cese se maneja por FRESCURA
 *      (si no llega otro anuncio en MESH_ALERTA_TTL_MS, la fuente expira). Asi
 *      ningun nodo queda trabado si pierde el mensaje de "ya paso".
 *    - CoAP NON confirmable a multicast: sin ACK (no tendria sentido con varios
 *      receptores). Se reemite periodicamente mientras dure la emergencia.
 *
 *  El transporte sigue siendo CoAP/CBOR sobre OpenThread (puerto 5683), igual
 *  que la telemetria, de modo que es coherente con el resto del sistema.
 * ========================================================================== */
#ifndef MESH_ALERTA_H
#define MESH_ALERTA_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Tipo de emergencia anunciada (campo "t" del CBOR). */
typedef enum {
    MESH_ALERTA_GAS  = 1,   /* gas combustible (Nodo 1)        */
    MESH_ALERTA_CO   = 2,   /* monoxido de carbono (Nodo 2/3)  */
    MESH_ALERTA_TEMP = 3,   /* sobretemperatura (Nodo 2)       */
} mesh_alerta_tipo_t;

/* Vida util de una alerta recibida. Si no llega otro anuncio en este tiempo,
 * la fuente de malla se considera expirada (frescura). Debe ser varias veces
 * el periodo de reemision del emisor para tolerar perdidas de paquetes. */
#define MESH_ALERTA_TTL_MS      8000

/* Periodo de reemision recomendado del emisor mientras dura la emergencia. */
#define MESH_ALERTA_REEMISION_MS 2000

/* Inicializa la capa de alerta de malla:
 *   - suscribe el nodo al grupo multicast realm-local (ff03::1),
 *   - registra el recurso CoAP "alerta" para recibir anuncios ajenos.
 * Debe llamarse DESPUES de otCoapStart() (es decir, al final de
 * coap_init_recursos()). 'nodo_propio' es el id del nodo (1,2,3): se usa para
 * ignorar los anuncios emitidos por uno mismo. */
void mesh_alerta_init(uint8_t nodo_propio);

/* Emite (o reemite) un anuncio de emergencia por multicast. Lo llama el nodo
 * que detecta el peligro local, periodicamente mientras la emergencia siga
 * vigente. Es no bloqueante y tolera fallos de red (solo registra aviso). */
void mesh_alerta_emitir(uint8_t zona, mesh_alerta_tipo_t tipo, uint8_t nodo_origen);

/* Devuelve true si hay una alerta de malla FRESCA (recibida hace menos de
 * MESH_ALERTA_TTL_MS). Opcionalmente filtra por tipo: pasar 0 acepta cualquier
 * tipo; pasar un mesh_alerta_tipo_t concreto exige ese tipo. El receptor la usa
 * como tercera fuente del OR de seguridad. */
bool mesh_alerta_activa(mesh_alerta_tipo_t tipo_filtro);

/* Ultimo nodo que origino una alerta fresca (0 si no hay). Solo informativo
 * (para logs/telemetria). */
uint8_t mesh_alerta_ultimo_origen(void);

#ifdef __cplusplus
}
#endif

#endif /* MESH_ALERTA_H */
