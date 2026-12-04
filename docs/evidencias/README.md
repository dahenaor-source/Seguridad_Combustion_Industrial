# Índice de evidencias visuales — TunnelSafe Mesh

**Fecha de las nueve fotografías y el video:** 30/11/2026, según los archivos aportados por el equipo. **Clasificación:** inspección visual y contraste con los README de los tres nodos.

**Registros seriales y funcionales:** [integración de la malla con los 3 nodos y la central, 04/12/2026](INTEGRACION_MALLA_3NODOS_2026-12-04.md), [integración de los nodos, 03/12/2026](INTEGRACION_NODOS_2026-12-03.md), [monitor y arranque seguro del Nodo 1, 04/12/2026](NODO1_MONITOR_SERIAL_2026-12-04.md), [log original de monitor del Nodo 1, 04/12/2026](NODO1_MONITOR_SERIAL_2026-12-04.txt), [log original de monitor del Nodo 3, 03/12/2026](NODO3_MONITOR_SERIAL_2026-12-03.txt), [diagnóstico eléctrico del Nodo 1, 30/11/2026](NODO1_DIAGNOSTICO_2026-11-30.md), [prueba serial local del Nodo 3, 30/11/2026](NODO3_PRUEBA_SERIAL_2026-11-30.md).

> Las imágenes prueban que existen montajes físicos y muestran componentes. No validan por sí solas voltajes, programación, exactitud de sensores, respuesta de actuadores ni comunicación Thread con BeaglePlay. La validación se registra por separado en la matriz y los logs.

## Evidencia general del sistema

| ID | Archivo | Descripción verificable | Alcance / limitación |
|---|---|---|---|
| **F-07** | [CONJUNTO_vista_superior_tres_nodos_2026-11-30.webp](fotos/conjunto/CONJUNTO_vista_superior_tres_nodos_2026-11-30.webp) | Vista superior general de los tres nodos sobre la mesa y el ventilador externo | Montaje conjunto visible; no demuestra interconexión o comunicaciones activas. |
| **F-08** | [CONJUNTO_vista_frontal_tres_nodos_2026-11-30.webp](fotos/conjunto/CONJUNTO_vista_frontal_tres_nodos_2026-11-30.webp) | Vista en perspectiva de los tres nodos y sus módulos con ventilador | Montaje conjunto visible; no demuestra interconexión o comunicaciones activas. |
| **F-09** | [CONJUNTO_vista_oblicua_tres_nodos_2026-11-30.webp](fotos/conjunto/CONJUNTO_vista_oblicua_tres_nodos_2026-11-30.webp) | Vista oblicua de montaje distribuido en tres baquelitas y actuadores | Montaje conjunto visible; no demuestra interconexión o comunicaciones activas. |

![F-08. Tres nodos montados en conjunto](fotos/conjunto/CONJUNTO_vista_frontal_tres_nodos_2026-11-30.webp)
*F-08. Montaje conjunto de los tres nodos sobre mesa de trabajo, con ventilador asociado al Nodo 2.*

## Nodo 1 — sensor combustible, relé y pilotos verde/rojo

| ID | Archivo | Descripción verificable | Limitación |
|---|---|---|---|
| **F-01** | [N1_detalle_lateral_rele_sensor_pilotos_2026-11-30.jpeg](fotos/nodo1/N1_detalle_lateral_rele_sensor_pilotos_2026-11-30.jpeg) | Vista diagonal de la baquelita con ESP32-C6, sensor de gas, relé y pilotos LED verde/rojo | No prueba cambio real de contactos ni circuito energizado; no hay válvula física. |
| **F-02** | [N1_vista_superior_sensor_rele_leds_2026-11-30.webp](fotos/nodo1/N1_vista_superior_sensor_rele_leds_2026-11-30.webp) | Vista superior del prototipo: GPIO/control, relé y LEDs verde/rojo en maqueta | No prueba cambio real de contactos ni circuito energizado; no hay válvula física. |

![F-02. Nodo 1, vista superior](fotos/nodo1/N1_vista_superior_sensor_rele_leds_2026-11-30.webp)
*F-02. Vista superior: el relé conmuta dos pilotos como simulación de corte, según diseño; mediciones parciales en [diagnóstico Nodo 1](NODO1_DIAGNOSTICO_2026-11-30.md).*

## Nodo 2 — sensor de CO, sensor digital, relé y ventilador

| ID | Archivo | Descripción verificable | Limitación |
|---|---|---|---|
| **F-03** | [N2_vista_oblicua_sensores_ventilador_2026-11-30.jpeg](fotos/nodo2/N2_vista_oblicua_sensores_ventilador_2026-11-30.jpeg) | Vista oblicua del nodo con relé, sensores y ventilador de extracción | No confirma motor en movimiento ni lectura BMP180/CO. |
| **F-04** | [N2_vista_superior_montaje_ventilador_2026-11-30.jpeg](fotos/nodo2/N2_vista_superior_montaje_ventilador_2026-11-30.jpeg) | Vista superior de placa, conexiones del relé, sensor MQ, sensor digital y ventilador | No confirma motor en movimiento ni lectura BMP180/CO. |
| **F-05** | [N2_vista_lateral_conexion_ventilador_2026-11-30.jpeg](fotos/nodo2/N2_vista_lateral_conexion_ventilador_2026-11-30.jpeg) | Vista lateral del montaje que muestra la carga del ventilador y módulo relé | No confirma motor en movimiento ni lectura BMP180/CO. |

![F-04. Nodo 2 con ventilador de maqueta](fotos/nodo2/N2_vista_superior_montaje_ventilador_2026-11-30.jpeg)
*F-04. Nodo de extracción física; el sensor digital actual en firmware es BMP180 GY-68, pendiente de validación I²C documentada.*

## Nodo 3 — pasillo, MQ-7, LED convencional y buzzer

| ID | Archivo | Descripción verificable | Limitación |
|---|---|---|---|
| **F-06** | [N3_detalle_placa_mq7_buzzer_led_2026-11-30.jpeg](fotos/nodo3/N3_detalle_placa_mq7_buzzer_led_2026-11-30.jpeg) | Placa ESP32-C6 con MQ-7, buzzer, regulador y LED convencional transparente | Fotografía estática; la respuesta a falla requiere log/video. |

| **F-00 (anterior)** | [N3_montaje_USB_previo_2026-11-30.webp](fotos/N3_montaje_USB_previo_2026-11-30.webp) | Imagen de un montaje previo del Nodo 3, ya existente en GitHub. | Mantener sin sobrescribir; no sustituye fotos nuevas. |
| **V-01** | [N3_demostracion_serie_y_baliza_2026-11-30.mp4](video/N3_demostracion_serie_y_baliza_2026-11-30.mp4) | Video de ~22 s: Nodo 3 con LED visible, segmentos de monitor serial, placa alimentada por USB. | No acredita conexión BeaglePlay, calibración de ppm ni todos los casos PV-05. |

![F-06. Nodo 3, vista lateral](fotos/nodo3/N3_detalle_placa_mq7_buzzer_led_2026-11-30.jpeg)
*F-06. Montaje actual con LED convencional y buzzer. Comportamiento reportado en [registro serial del Nodo 3](NODO3_PRUEBA_SERIAL_2026-11-30.md).*

## Identificación y trazabilidad

1. **Nodo 1** se distingue por el relé y los dos LED indicadores (verde/rojo), simulación de electroválvula.
2. **Nodo 2** se distingue por el ventilador externo y el módulo de relé, asociados al sensor MQ-7 y al sensor de temperatura BMP180.
3. **Nodo 3** se distingue por el buzzer negro y el LED convencional transparente junto al sensor MQ-7.
4. **Conjunto**: tres baquelitas visibles en una misma disposición, con ventilador. No hay BeaglePlay visible.

## Relación con la rúbrica y tareas pendientes

- **Carcasa prototipo:** las fotos muestran placas sobre baquelitas perforadas, pero no documentan las carcasas definitivas exigidas. Añadir fotos del cierre mecánico, acceso a conectores/LED y prensaestopas cuando estén montadas.
- **SBC–microcontrolador:** ninguna foto muestra BeaglePlay ni el enlace real; anexar consola `otbr-agent`, `ot-ctl`, comandos CoAP y captura de red cuando los compañeros lo implementen.
- **Verificación cruzada:** en [MATRIZ_DE_VERIFICACION.md](../MATRIZ_DE_VERIFICACION.md), cada ensayo debe incluir implementador y verificador real distintos, fecha, método y evidencia.
- **Video final:** V-01 es una demostración parcial de N3, no sustituye el video explicativo final del proyecto integrado.
- **Proveniencia:** conservar los archivos originales locales y los logs; no afirmar que las fotos verifican conexiones que no se pueden ver en su cara soldada.

## Nombres de archivo y rutas

Los nueve archivos originales del usuario fueron copiados **sin alterar sus píxeles** y renombrados de manera descriptiva para uso en GitHub. En total: **2 Nodo 1, 3 Nodo 2, 1 Nodo 3 y 3 conjunto; además de 1 video Nodo 3**. La fotografía antigua F-00 permanece en su ubicación previa.


---

## Guía del video demostrativo

**Fecha de corte:** 30/11/2026. **Entregable requerido** por la rúbrica, **pendiente de grabación e integración**. Duración sugerida 4–6 min (ajustar a la consigna del profesor).

### Estructura propuesta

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

### Tomas imprescindibles

- [ ] Plano conjunto rotulado de los tres nodos y la BeaglePlay (cuando esté integrada).
- [ ] PCB Nodo 1 por delante/atrás, explicación de simulación de electroválvula con LEDs (no gas real).
- [ ] Nodo 2 con sensor BMP180, relé y extractor (o aclaración de ausencia de prueba).
- [ ] Nodo 3 con salida serial observable en Linux (`/dev/ttyUSB*` o `/dev/ttyACM*`, según hardware) y luz/sonido de alarma. No presentar el registro histórico de otro sistema como prueba ejecutada bajo Linux.
- [ ] Prueba de comunicación CoAP **real** desde BeaglePlay a un nodo (no usar solo anuncios OpenThread).
- [ ] Bring-up con cronómetro y sin terminal; factory reset físico y nuevo asistente.
- [ ] Panel web, cinco LEDs y métricas `/proc`, `/sys`, `ss`, tráfico RX/TX.
- [ ] Carcasas (si existieren) y fijación/cuidado del cableado.
- [ ] Rótulos de autores, pruebas cruzadas y referencia a `docs/USO_IA.md`.

### Seguridad y edición

- No conectar ni desconectar módulos con alimentación activa. Para el video de falla N3, filmar montaje apagado, registrar el estado al arrancar y repetir recuperación con alimentaciones cortadas. Se pueden mostrar cortes temporales claramente rotulados, sin fingir operación continua.
- No utilizar mezclas inflamables ni generar CO en un recinto ocupado.
- Identificar claramente resultados simulados y estados pendientes.
- Guardar video en repositorio **si el peso lo permite**, o enlace externo verificado en este archivo. Agregar fecha, duración, responsables y commit ensayado.

**Video final:** [PENDIENTE DE URL/ARCHIVO]. **Responsable de grabación:** [Nombre]. **Verificador:** [Otro nombre].

### Anexo visual disponible (30/11/2026)

Existe [V-01, video preliminar del Nodo 3](video/N3_demostracion_serie_y_baliza_2026-11-30.mp4), de alrededor de 22 segundos, con planos de la placa y monitor serial. Puede usarse como **material de apoyo** al editar el video final. No demuestra de forma independiente la comunicación con BeaglePlay, el bring-up/reset ni todos los ensayos de la matriz. Las fotografías clasificadas están en el [índice de evidencias visuales](README.md).
