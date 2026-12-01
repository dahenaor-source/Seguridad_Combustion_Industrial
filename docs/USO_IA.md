# Declaración explícita de uso de inteligencia artificial

**Proyecto:** TunnelSafe Mesh — Seguridad de Combustión Industrial. **Corte:** 30/11/2026. Esta declaración está escrita para revisión y adopción por el equipo; confirmar los nombres de cada usuario y adjuntar las exportaciones íntegras de conversaciones antes de entregar.

## 1. Herramienta, mecanismos y propósitos

Se utilizó asistencia conversacional mediante **ChatGPT (OpenAI)** en diversas etapas del trabajo académico: interpretación de rúbrica, adaptación conceptual de túneles a recintos de hornos/calderas, revisión de topología y lógica de riesgos, identificación de pines, generación/explicación de procedimientos eléctricos, guías de monitorización serial y entorno Linux, análisis de mensajes del firmware, redacción y organización de documentación y matriz de verificación.

Según constancias del proyecto, también se consultaron asistentes conversacionales en otros pasos de montaje (por ejemplo, instrucciones de un regulador mostradas en una captura). **No se atribuye a un modelo específico la autoría total del código sin que el equipo verifique el historial de desarrollo.**

### Mecanismos de uso

1. Se proporcionaron requisitos técnicos, código del repositorio, BOM y preguntas puntuales.
2. Se solicitaron explicaciones de conexiones, diagnósticos y estructura de pruebas.
3. El equipo ejecutó mediciones reales de continuidad/resistencia, observó hardware y compartió registros del puerto serial.
4. La información sugerida se contrastó con el firmware de `main`, los resultados instrumentales y, cuando correspondía, hojas de datos; los hallazgos se corrigieron en la documentación.
5. Se separaron las **inferencias de IA** de las **observaciones reales del estudiante**.

## 2. Evidencia de verificación humana

| Sugerencia o contenido asistido por IA | Cómo se verificó / hallazgo | Estado real |
|---|---|---|
| Pines N1 GPIO2 y GPIO4, y N3 GPIO3/GPIO10/GPIO11 | Comparación con constantes de los `.c` de ESP-IDF y tablas README | Documentación/código coinciden; seguridad de niveles eléctricos aún pendiente |
| Relé N1 en reposo | Multímetro: COM–NC con continuidad y COM–NO abierto | Observado sin energización |
| LED rojo N1 y resistencias | Multímetro: 330–335 Ω y caída de diodo 1,6–2,2 V | Recorrido nominal reportado; encendido final no demostrado |
| Regulador «Buck» de N1 | Identificación real **L7805ACV**, lineal, no Buck conmutado; IN/GND/OUT comprobados | Corrección documental; prueba bajo tensión pendiente |
| Sensor y alarma N3 | registro USB-serie a 115200 baudios, logs `falla=0/1`, `baliza=OFF/ON`; parpadeo/sonido constatados | **Función local observada**; inspección de potencia pendiente |
| Seguridad de control N3 | Se detectó riesgo de conectar buzzer de 5 V directamente a GPIO10 y se recomendó verificar corriente/driver | Pendiente medición y, si hace falta, corrección hardware |
| Integración Thread–BeaglePlay | Logs solo muestran anuncios OpenThread del N3, no paquetes CoAP inter-nodos | **No validado**; no afirmar integración |
| Métricas de BeaglePlay, UI y reset | Son parte de la propuesta, compañeros aportarán implementación y prueba | **Pendiente** |

## 3. Resultados y registros de las conversaciones

Se aporta un [resumen auditable de los resultados](ia/RESULTADOS_CHATS.md), más los registros de [Nodo 1](evidencias/NODO1_DIAGNOSTICO_2026-11-30.md) y [Nodo 3](evidencias/NODO3_PRUEBA_SERIAL_2026-11-30.md). El reglamento solicita **incluir los resultados de los chats**: estos resúmenes **no sustituyen una exportación íntegra**. El equipo debe adjuntar PDFs/capturas/archivo de transcripción de las conversaciones relevantes, con fecha, preguntas, respuestas y el contraste realizado. Si hubiera información personal, ocultarla en la copia académica.

## 4. Correcciones a respuestas generadas por IA

- Se diferenció un LED **indicador convencional** (N3) de un LED estrella; no usar MOSFET de potencia para el indicador sin motivo.
- El Nodo 1 no tiene una válvula física; representar su simulación con LEDs y relé sin atribuir corte mecánico real.
- Un dato `CO=6.8%` en consola **no representa 6,8% de CO atmosférico ni ppm calibrados**.
- La marca `falla=0` muestra únicamente el filtro de plausibilidad de la aplicación, no certificación del sensor.
- El aviso `Send Advertisement` de OpenThread **no prueba conectividad completa**.
- En mediciones de circuitos soldados, 35 Ω entre alimentaciones y GND puede reflejar cargas en paralelo; no certificar como corto ni como comportamiento correcto sin análisis.
- No inferir un flasheo o compilación por haber abierto el monitor serie. El registro original identifica el equipo de captura y las herramientas realmente usadas, y se conserva sin reetiquetarlo como ensayo de Linux.

## 5. Responsabilidad y limitaciones

Las decisiones finales sobre conexiones eléctricas, revisión de seguridad, código incorporado, experimentos, mediciones y redacción entregada son responsabilidad del equipo. La IA no sustituyó pruebas ni validación de requisitos. Los dispositivos MQ y el prototipo **no constituyen un sistema industrial certificado de detección de gases**. No se ensayarán alarmas con fugas reales de combustible.

**Revisión por:** I1: ________, I2: ________, I3: ________  
**Fecha/firma de aceptación de esta declaración:** ____________________
