# Guion y lista de tomas — video explicativo

**Fecha de corte:** 30/11/2026. **Entregable requerido** por la rúbrica, **pendiente de grabación e integración**. Duración sugerida 4–6 min (ajustar a la consigna del profesor).

## Estructura propuesta

| Minuto aprox. | Qué mostrar | Explicación y evidencia |
|---|---|---|
| 00:00–00:35 | Foto/vista de los tres nodos y recinto simulado | Problema de CO frente a fuga combustible; distintas respuestas y límite de prototipo |
| 00:35–01:15 | Diagramas + conexiones físicas | BeaglePlay Linux, 3 ESP32-C6, Thread/CoAP/CBOR; mencionar qué se integró realmente |
| 01:15–02:05 | N1 | MQ combustible, GPIO2, relé GPIO4, LED verde/rojo **simulan** válvula; si aún no se validó, mostrar como «en pruebas» |
| 02:05–02:45 | N2 | MQ-7 y BMP180 por I²C, salida de extractor, prueba segura con estímulo simulado |
| 02:45–03:35 | N3 + monitor serie | Lectura normal, alarma al desconectar sensor (hacerlo solo sin alimentación), LED y buzzer, retorno al reconectar; mostrar registro de log anterior y nueva repetición segura |
| 03:35–04:35 | BeaglePlay / web / bring-up / reset | Demostrar solo cuando esté implementado; si falla, explicar bloqueo y evidencia real |
| 04:35–05:15 | Instrumentación | RSS/CPU, interfaz red, puertos UDP y test de memoria con herramientas nativas |
| 05:15–05:45 | Matriz, roles e IA | Presentar verificación cruzada y proceso de revisión del contenido generado por IA |

## Tomas imprescindibles

- [ ] Plano conjunto rotulado de los tres nodos y la BeaglePlay (cuando esté integrada).
- [ ] PCB Nodo 1 por delante/atrás, explicación de simulación de electroválvula con LEDs (no gas real).
- [ ] Nodo 2 con sensor BMP180, relé y extractor (o aclaración de ausencia de prueba).
- [ ] Nodo 3 con salida serial observable en Linux (`/dev/ttyUSB*` o `/dev/ttyACM*`, según hardware) y luz/sonido de alarma. No presentar el registro histórico de otro sistema como prueba ejecutada bajo Linux.
- [ ] Prueba de comunicación CoAP **real** desde BeaglePlay a un nodo (no usar solo anuncios OpenThread).
- [ ] Bring-up con cronómetro y sin terminal; factory reset físico y nuevo asistente.
- [ ] Panel web, cinco LEDs y métricas `/proc`, `/sys`, `ss`, tráfico RX/TX.
- [ ] Carcasas (si existieren) y fijación/cuidado del cableado.
- [ ] Rótulos de autores, pruebas cruzadas y referencia a `docs/USO_IA.md`.

## Seguridad y edición

- No conectar ni desconectar módulos con alimentación activa. Para el video de falla N3, filmar montaje apagado, registrar el estado al arrancar y repetir recuperación con alimentaciones cortadas. Se pueden mostrar cortes temporales claramente rotulados, sin fingir operación continua.
- No utilizar mezclas inflamables ni generar CO en un recinto ocupado.
- Identificar claramente resultados simulados y estados pendientes.
- Guardar video en repositorio **si el peso lo permite**, o enlace externo verificado en este archivo. Agregar fecha, duración, responsables y commit ensayado.

**Video final:** [PENDIENTE DE URL/ARCHIVO]. **Responsable de grabación:** [Nombre]. **Verificador:** [Otro nombre].

## Anexo visual disponible (30/11/2026)

Existe [V-01, video preliminar del Nodo 3](evidencias/video/N3_demostracion_serie_y_baliza_2026-11-30.mp4), de alrededor de 22 segundos, con planos de la placa y monitor serial. Puede usarse como **material de apoyo** al editar el video final. No demuestra de forma independiente la comunicación con BeaglePlay, el bring-up/reset ni todos los ensayos de la matriz. Las fotografías clasificadas están en el [índice de evidencias visuales](evidencias/INDICE_FOTOGRAFIAS.md).
