# Registro N1 — diagnóstico eléctrico de baquelita (ensayos reportados hasta 30/11/2026)

**Módulo:** Nodo 1 (tren de gas). **Responsable de implementación:** por identificar (I2/I3 según reparto real). **Verificador independiente:** pendiente de firma. **Instrumento:** multímetro digital, sin registrar modelo/rangos/fecha de calibración. **Condición:** continuidad/resistencia sin alimentación. **Fuente principal:** resultados comunicados durante la conversación de montaje; sin fotos asociadas individualmente a cada medición.

## 1. Versión real de la maqueta

- ESP32-C6, sensor MQ en GPIO2 vía divisor 10k/15k (firmware `MQ-6`, BOM antiguo `MQ-4`: **verificar marca física**).
- Módulo relé 5 V de contactos COM, NO y NC, control previsto en GPIO4. Terminales de alimentación `DC+` y `DC−` y entrada `IN`; serigrafía menciona HIGH/LOW, pero no se comprobó su lógica de disparo/compatibilidad con GPIO 3,3 V.
- **Sin electroválvula física.** COM se dirige al positivo de 5 V y el contacto NO alimenta el LED verde (apertura simulada); NC alimenta el LED rojo (cierre simulado). Cada LED convencional requiere resistor propio 330 Ω.
- Alimentación fabricada con **L7805ACV** (regulador lineal 12→5 V, no Buck conmutado), condensador de salida 100 µF de ≥25 V y condensador de entrada de ≥25 V. La ESP32-C6 se preveía alimentar por USB.

## 2. Resultados comunicados

| Prueba y puntos | Resultado | Evaluación de este registro |
|---|---|---|
| Continuidad +5V–GND inicialmente | No pita / OL | Ausencia de pito no implica resistencia infinita; revisar en ohmios |
| Continuidad GND común con ESP32-C6, MQ y `DC−` | Pita en los tres | Cableado GND parece unido |
| +5V–`DC+` del relé | Pita | Alimentación relé enlazada |
| COM–NC / COM–NO en reposo y aislados | Pita / OL | Contactos de relé coherentes sin alimentación |
| Resistencia LED rojo individual | 0,335 kΩ ≈ 335 Ω | Coherente con R nominal 330 Ω |
| NC→ánodo LED rojo (a través de R) | ≈330 Ω | Circuito serie resistivo presente |
| Cátodo LED rojo→GND | Pita | Retorno presente |
| LED rojo en modo diodo después de soldar | 1,6–2,2 V, sin emisión visible | Caída compatible con diodo rojo; corriente insuficiente para encenderlo es posible |
| COM→GND y `DC+`→GND | 34,9 Ω y 35,0 Ω | Camino resistivo común; no concluir corto |
| Positivo C salida 100 µF→`DC+` | ≈0 Ω | Positivo de condensador unido a línea 5V |
| Negativo C salida→GND | Pita ~0 Ω | Retorno correcto |
| L7805 pata 2→GND | Pita | Patilla de referencia conectada |
| L7805 pata 1→entrada 12V; pata 3→`DC+` | Pita / Pita | Enlaces de entrada/salida identificados |
| Condensador de entrada +→pata1 y −→GND | Pita / Pita | Conexiones nominales; tensión nominal ≥25 V |
| Entrada 12V→GND | OL o muy alto | No se detectó cortocircuito franco |
| Salida 5V→GND y VCC MQ→GND | ≈35 Ω ambos | Lecturas de circuito ensamblado: **no atribuir exclusivamente al calefactor** |
| +12V→GPIO2/GPIO4/3V3 | Resistencias variables | Insuficiente para validar aislamiento de alimentación |
| +5V→3V3 | Primera lectura 0Ω, repetición variable; luego 1,958k/1,88k en modo no determinado | Resultado ambiguo: **inspección física y prueba de aislamiento pendientes** |

## 3. No probado todavía

- **No se registró encendido controlado de la salida L7805** ni tensión OUT de 5,0 V bajo carga en esta ronda; tampoco corriente, temperatura o consumo del relé.
- No se ha documentado comprobación bajo tensión de que `IN` acepta 3,3 V y si activa con HIGH o LOW.
- **No se verificó físicamente** que LED verde y LED rojo sigan lógica mutuamente excluyente cuando el firmware conmuta GPIO4.
- No se pudo identificar de forma aislada la causa de los 35 Ω ni descartar definitivamente cableado 5V↔3V3.
- No hay evidencia de control remoto `/act/cutoff` desde BeaglePlay.

## 4. Próxima verificación cruzada recomendada

1. Inspección/foto por ambas caras del circuito y etiqueta real MQ; mapa de pines y soldaduras.
2. Verificar aislamientos con ESP32-C6 separado de cualquier alimentación de 5/12 V y continuidad de señales GPIO.
3. Validar `IN` del relé y circuito de LEDs con fuente controlada o banco supervisado, **sin gas real**.
4. Ensayar conexión USB del ESP32-C6 solo cuando el aislamiento 3V3/5V esté físicamente comprobado.
5. Capturar serial, video y lectura de multímetro con fecha y dos firmas.

**Limitación:** Las señales verde/rojo son **simulación de estado de válvula**; ante corte total de energía ambos LEDs se apagan, sin prueba de cierre mecánico. Esta maqueta no es un dispositivo apto para gobernar una acometida de gas.
