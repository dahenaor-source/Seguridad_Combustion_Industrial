# Evidencia N3 — monitor serial, alarma local y reconexión de MQ-7

**Fecha:** 30/11/2026. **Nodo:** 3, pasillo de operarios (ESP32-C6). **Resultado:** **OBS-P**, funcionamiento local observado; verificación independiente aún sin firma. **Referencia firmware:** `firmware/nodo3_pasillo/main/nodo3_pasillo.c`.

## 1. Montaje probado

- ESP32-C6 conectado al PC Windows mediante USB, interfaz serial **CH343 COM9**.
- Sensor **MQ-7**, AO al GPIO3 mediante divisor 10 kΩ / 15 kΩ (conexión nominal del proyecto).
- Buzzer que el equipo escuchó durante alarma; LED **convencional** visible parpadeando; firmware usa GPIO10 y GPIO11.
- No hay LED estrella ni MOSFET de potencia usado para el LED normal; comprobar si aún quedaron componentes del circuito original montados y su aislamiento.
- Precaución pendiente: confirmar corriente real del buzzer de 5 V y si necesita etapa de transistor, porque el README anterior sugiere control directo GPIO10.

## 2. Herramientas / reproducibilidad

- Windows PowerShell 5.1, Python 3.11.0, `pyserial` 3.5; puerto reconocido como `USB-Enhanced-SERIAL CH343 (COM9)`, estado OK.
- Comandos para inspección (solo monitor, **no flasheo**):

```powershell
py --version
py -m pip install pyserial
py -m serial.tools.miniterm COM9 115200
```

- `idf.py` **no era reconocido** en PowerShell durante la prueba; por tanto NO afirmar que se compiló/flasheó desde Windows en esta sesión. El firmware **ya grabado** se ejecutó.
- La fuente de 12 V y el circuito de carga requieren verificación independiente de seguridad. Reconectar/desconectar el MQ-7 **solo con las fuentes apagadas** en futuras repeticiones.

## 3. Registro de consola comunicado

**Lectura normal:**

```text
I (300519) nodo3_pasillo: CO=7.0% baliza=OFF (rem=0 loc=0) falla=0
I (330519) nodo3_pasillo: CO=6.8% baliza=OFF (rem=0 loc=0) falla=0
```

**Se retiró físicamente el sensor MQ-7 (según relato del equipo):**

```text
W (550519) nodo3_pasillo: MQ-7 implausible (0 mV) -> posible sonda desconectada
W (550519) nodo3_pasillo: BALIZA ACTIVADA (remota=0 local=1)
I (550519) nodo3_pasillo: CO=9.3% baliza=ON (rem=0 loc=1) falla=1
W (551519) nodo3_pasillo: MQ-7 implausible (0 mV) -> posible sonda desconectada
```

**Se reinstaló el sensor MQ-7 (confirmado por el equipo):**

```text
I (560519) nodo3_pasillo: Baliza apagada (sin condicion de alarma)
I (570519) nodo3_pasillo: CO=9.6% baliza=OFF (rem=0 loc=0) falla=0
```

**Comunicación RF observada:**

```text
I(275799) OPENTHREAD:[I] Mle-----------: Send Advertisement (ff02:0:0:0:0:0:0:1)
I(275799) OPENTHREAD:[I] MeshForwarder-: Sent IPv6 UDP msg, len:90, ...
I(544719) OPENTHREAD:[I] Mle-----------: Send Announce on channel 13
I(565969) OPENTHREAD:[I] Mle-----------: Send Announce on channel 14
```

Los anuncios por canales 13 y 14 **no prueban cambio del canal operativo de la malla**; la aplicación utiliza canal 25 por defecto y se requiere comprobar el estado de red efectivamente unido. Tampoco prueban intercambio con BeaglePlay.

## 4. Interpretación y alcance

| Verificación | Evidencia | Conclusión |
|---|---|---|
| Serie Windows→ESP32 | Miniterm COM9, mensajes válidos | **Observado** |
| Tarea de adquisición ADC | `CO=7.0%` / `6.8%` | **Observado** que código calcula índice; no ppm |
| Detección de sensor inválido | aviso 0 mV, `falla=1` | **Observado** |
| Control local de alarma | `baliza=ON`; LED parpadea y buzzer suena según equipo | **Observado** físicamente |
| Recuperación de señal | equipo reconecta sensor y aparece `falla=0`, `baliza=OFF` | **Observado** |
| Red Thread integrada | solo anuncios RF | **NO demostrado** |
| Recurso CoAP de control desde SBC | sin log/captura de orden real | **NO demostrado** |
| CO en ppm | índice de voltaje (0–100), MQ-7 requiere calibración | **NO demostrado** |
| Seguridad eléctrica de buzzer | se escuchó funcionando, sin medición corriente | **PEND** |

**Histeresis del código:** alarma local `CO índice >=45`; apagado `<=30`; además se activa por falla de plausibilidad. Es un **índice normalizado experimental**, no un porcentaje de CO ni un umbral industrial.

## 5. Repetición independiente y anexos pendientes

**Implementó:** I2 (confirmar nombre y commit). **Verifica:** I1 (propuesta según matriz, firma pendiente). Para completar PV-11: registrar hora, tester independiente, video de alarma/retorno, terminal serie, fuente, voltajes y mensaje de control real. No se debe ensayar liberando gases peligrosos.

**Foto de montaje ya disponible**: [N3_montaje_USB_previo_2026-11-30.webp](fotos/N3_montaje_USB_previo_2026-11-30.webp). Esta foto ilustra el hardware y el USB, **no** la secuencia serial de falla.

Las fotos nuevas de tres nodos, pruebas y alarmas suministradas en el chat se deben guardar en `docs/evidencias/fotos/` y enlazar desde [INDICE_FOTOGRAFIAS.md](INDICE_FOTOGRAFIAS.md). Las nueve imágenes de ese mensaje no se suministraron como archivos copiables a esta carpeta; **no se inventan ni reutilizan enlaces inexistentes**.
