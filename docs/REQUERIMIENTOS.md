# Análisis de requerimientos — Seguridad de Combustión Industrial

**Corte:** 04/12/2026. Estos son los requerimientos de la **versión final académica**. Las métricas son **criterios de aceptación propuestos**, no resultados logrados. RF-XX = funcional, RNF-XX = no funcional.

> **Estado de prueba (columna derecha):** ✅ **OBS-P** = observado en placa, pendiente de la
> firma de un verificador distinto para pasar a APROB (RNF-07). ⏳ = lo que falta. El resumen
> por prueba está en [MATRIZ_DE_VERIFICACION.md §0](MATRIZ_DE_VERIFICACION.md) y el cómo
> ejecutarlas en [PROTOCOLO_DE_PRUEBAS.md](PROTOCOLO_DE_PRUEBAS.md).

## 1. Requerimientos funcionales

| ID | Requerimiento | Criterio verificable y alcance | Estado documental |
|---|---|---|---|
| RF-01 | Bring-up de BeaglePlay | En ausencia de configuración, crear portal local de instalación sin consola; definir zonas, red y parámetros; registrar tiempo | ✅ **OBS-P parcial** (03/12): portal web de bring-up operativo (WiFi + zonas + umbrales → `config.json`). ⏳ Falta cronometraje con usuario externo (<3 min) y firma |
| RF-02 | Factory reset | Mantener botón USR ≥5 s, borrar configuración apropiada y regresar a bring-up, con señal visual y prueba posterior | ✅ **OBS-P parcial** (03/12): `factory-reset.service` detecta el botón USR y borra WiFi+dataset+config. ⏳ Falta probar el ciclo completo con señal visual y firma |
| RF-03 | SBC–microcontroladores/Thread | OTBR con RCP, comunicación IPv6 con ≥1 ESP32-C6, y prueba de intercambio real con tres nodos | ✅ **OBS-P (07/12):** los 3 nodos en la malla y la central sondeándolos por CoAP; captura `tcpdump` de 278 paquetes con GET/respuesta CBOR/PUT+ACK (PV-12). ⏳ Falta firma física para APROB |
| RF-04 | Sensado y telemetría | N1 índice sensor MQ, N2 MQ-7+BMP180 temperatura, N3 MQ-7, lectura ADC/I²C, `GET /env/air` y registros trazables | ✅ **OBS-P:** los 3 nodos leen su sensor y publican telemetría CoAP (observado en log 04/12); MQ-6 del N1 calibrado. ⏳ Falta firma cruzada |
| RF-05 | Acción diferenciada | N1 relé + LEDs **simulan** válvula, N2 extractor, N3 aviso; simulación eléctrica ante fuga y CO sin atmósfera peligrosa | ✅ **OBS-P:** N1 válvula abre/cierra (LED verde/rojo), N2 extractor gira, N3 baliza/buzzer — los tres observados en placa (04/12). ⏳ Falta firma cruzada y cronometraje |
| RF-06 | Falla, frescura y fail-safe | Sensor inválido, edad de trama Max-Age 60 s, timeout nodo 93 s según especificación; verificar reacción central y local por separado | ✅ **OBS-P parcial:** fail-safe por sensor inválido observado (N1 corta, N3 alarma). ⏳ Faltan las temporizaciones de frescura (Max-Age 60 s / timeout 93 s) medidas |
| RF-07 | Autonomía | Ejecutar acción de seguridad local y probar independencia al apagar la BeaglePlay | ✅ **OBS-P (07/12):** verificado con la **central apagada** (`poweroff`): cada nodo actuó de forma autónoma (extractor N2 por CO, válvula N1 por gas/falla, baliza N3 local). Se añadió además **coordinación P2P entre nodos** por multicast (malla), de modo que la evacuación entre zonas funciona sin central (PV-07). ⏳ Falta firma física para APROB |
| RF-08 | UI + señalización | 5 LEDs centrales y seguimiento web, alarmas, información de zonas y estado verificables por operador no experto | ✅ **OBS-P parcial** (02–03/12): panel web operativo y 5 LEDs USR mapeados. ⏳ Falta contraste de estados con nodos reales y firma |
| RF-09 | Instrumentación soft | CPU, RSS/VmSize, estado de UART/RCP, `/proc`/`/sys`, interfaces RX/TX, puertos UDP6 y mediciones reproducibles | ⏳ **PEND:** medir RSS/CPU/puertos del demonio 30 min en la BeaglePlay (PV-09) |
| RF-10 | Seguridad en mensajes | Rechazar mensajes de actuación no autenticados y registrar intento; DTLS/HMAC según arquitectura | ⏳ **PEND:** enviar orden CoAP desde cliente ajeno a la malla y comprobar rechazo (PV-10) |
| RF-11 | Estado de alarma local del Nodo 3 | Ante ADC inválido, LED y buzzer activados; tras recuperar señal válida, desactivar si no hay condición remota/local | ✅ **OBS-P:** observado 30/11 y 04/12; umbral de plausibilidad ajustado (30 mV + antirrebote) elimina falsa alarma en reposo. ⏳ Falta verificador independiente |
| RF-12 | Simulación de electroválvula en N1 | LED verde indica contacto NO (relé activado), rojo NC (relé desactivado); no reportar solenoide física | ✅ **OBS-P:** válvula arranca cerrada, abre por rearme web (LED verde), cierra por gas (LED rojo), rechaza rearme con peligro — observado 04/12. ⏳ Falta verificador independiente |

## 2. Requerimientos no funcionales

| ID | Indicador/criterio de aceptación | Evidencia necesaria | Estado de prueba |
|---|---|---|---|
| RNF-01 | Demonio Linux compilado C/C++17, objetivo <15 MB RSS, <10 % CPU estable, Valgrind sin pérdidas definitivas | Compilación, `/proc`, `top`/`ps`, Valgrind/perf/strace y procedimiento | ⏳ **PEND** — medición en la BeaglePlay (PV-09). Nota: el demonio final es **Python**, no C/C++; revisar el criterio con el profesor |
| RNF-02 | Enlaces RF objetivo RSSI >−70 dBm, PER <1 %, latencia OTBR <100 ms (condiciones especificadas) | medición de señales, capturas e identificación del escenario | ✅ **OBS-P parcial** — en los logs la malla opera con RSSI típicos de −50 a −85 dBm. ⏳ Falta medir PER y latencia de forma controlada |
| RNF-03 | Reconvergencia Thread objetivo ≤8 s con nodo router caído | topología con ruta alternativa, cronómetro y `ot-ctl`/logs | ⏳ **PEND** — derribar un router intermedio y cronometrar la reconvergencia (PV-06) |
| RNF-04 | Bring-up para no experto objetivo <3 min sin terminal | usuario externo, manual, cronometraje y evidencia visual | ⏳ **PEND** — cronometrar el bring-up con un usuario externo (PV-01) |
| RNF-05 | Baquelitas estables, cableado protegido y carcasa prototipo con acceso USB/reset y ventilación de sensores | fotografías y lista de inspección | ✅ **OBS-P parcial** — montajes fotografiados; se detectó y corrigió **cableado flojo** (contacto intermitente del sensor N1, alimentación del extractor N2). ⏳ Falta carcasa final e inspección firmada (PV-14) |
| RNF-06 | Seguridad eléctrica de banco: ninguna señal GPIO >3,3 V, ausencia de corto, etapas de salida dentro de corriente/tensión nominal | multímetro, foto de conexiones y registro de revisión | ✅ **OBS-P parcial** — mediciones de banco del N1 (L7805, relé, divisor, LED) registradas; VCC sensores ≈5 V. ⏳ Falta registro completo firmado (PV-13) |
| RNF-07 | Trazabilidad y reproducibilidad: cada prueba con autor, verificador distinto, fecha, herramienta y archivo de evidencia | matriz y registros firmados | ⏳ **PEND (clave)** — la matriz y el protocolo ya definen implementador/verificador/evidencia, pero **faltan las firmas cruzadas** que elevan OBS-P → APROB (PV-15) |

## 3. Criterios comunes de validación

- **Diseñado** no equivale a **implementado**; **mensaje serial** no equivale a **sensor calibrado**; **anuncio Thread** no equivale a **malla integrada**.
- Índices de CO/gas 0–100 en la aplicación no corresponden a ppm ni a porcentajes volumétricos.
- El BMP180 mide temperatura/presión, **no humedad**; `h=0` en CBOR es reserva de formato, no lectura.
- N1 **no tiene electroválvula**: sus LEDs simulan estados del relé. La seguridad industrial no queda validada.
- N3 tiene LED convencional (no estrella). La adaptación eléctrica del buzzer de 5 V debe verificarse, aunque se haya observado sonido.
- La implementación BeaglePlay que aporten compañeros deberá revisarse antes de marcar RF-01/02/03/08/09 como cumplidos.

## 4. Relación con la rúbrica

| Exigencia | RF/RNF | Pruebas |
|---|---|---|
| SBC–MCU | RF-03, RF-07 | PV-06, PV-07, PV-12 |
| Sensado/actuación | RF-04, RF-05, RF-11, RF-12 | PV-03, PV-04A/B, PV-11, PV-13 |
| Bring-up / reset | RF-01, RF-02, RNF-04 | PV-01, PV-02 |
| Interfaz / carcasa | RF-08, RNF-05 | PV-08, PV-14 |
| Instrumentación | RF-09, RNF-01 | PV-09 |
| Seguridad de mensajes | RF-10 | PV-10 |
| Verificación cruzada | RNF-07 | Todas |

La matriz detallada está en [MATRIZ_DE_VERIFICACION.md](MATRIZ_DE_VERIFICACION.md).
