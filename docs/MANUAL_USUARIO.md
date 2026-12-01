# Manual de usuario y procedimientos — TunnelSafe Mesh

**Versión documental 30/11/2026.** **Estado:** manual de flujo **diseñado**, con BeaglePlay, portal y botón de restablecimiento **pendientes de integración**. No presentar como funcional hasta ejecutar PV-01 y PV-02.

## 1. Público y seguridad

Dirigido a operador no experto que instala una **maqueta académica** en una mesa de demostración. Nunca conectarla a hornos, tuberías o válvulas reales de combustible. No crear atmósferas inflamables ni producir CO para demostración. Los indicadores de gas son índices de señal, no ppm certificados. Mantener fuentes desconectadas antes de modificar conexiones.

## 2. Partes principales

| Equipo | Función visible | Comprobación necesaria |
|---|---|---|
| BeaglePlay | Unidad central Linux con LED de estado y panel web | implementación compañeros, Wi-Fi, RCP y servicio |
| N1 | Sensor de gas combustible + relé con **dos LEDs que simulan válvula** | los LEDs no prueban seguridad de gas real |
| N2 | Sensor de CO, temperatura BMP180 y extractor demostrativo | coherencia de umbral y extractor físico |
| N3 | Sensor de CO, LED convencional + buzzer | en banco se observó alarma local y recuperación |

## 3. Bring-up guiado (procedimiento previsto RF-01)

**Prerrequisitos:** montaje inspeccionado y autorización de energización, BeaglePlay con el servicio nuevo instalado y antena/RCP Thread verificados. **No realizar todavía sin ese firmware**.

1. Alimentar la central y esperar LED indicativo de configuración inicial.
2. Desde móvil/PC, buscar la red local anunciada por el equipo (nombre provisional `TunnelSafe-Setup`).
3. Abrir el asistente web indicado en la etiqueta o documentación del instalador; **URL/IP concreta por fijar por el equipo BeaglePlay**.
4. Registrar zona/recinto, identificadores de nodos, configuración de red, opciones de accesibilidad y parámetros no peligrosos.
5. Guardar, esperar confirmación, verificar que el panel muestra al menos un nodo y su telemetría.
6. Capturar cronómetro del proceso completo, errores y versión de firmware.

**Criterio de aceptación propuesto:** acceso al punto de configuración <20 s y primer nodo visible en <3 min sin consola; ambos **pendientes de medición**. Esta es la secuencia requerida por la rúbrica, no una función ya comprobada.

## 4. Operación normal (pendiente de integración)

- El panel muestra la condición de cada nodo y marca errores de sonda, telemetría atrasada o pérdida de comunicación.
- N1: verde = contacto del relé que **simula** válvula abierta; rojo = contacto que simula cerrada **mientras haya 5V**. Si se pierde alimentación ambos estarán apagados.
- N2: controla un extractor de maqueta ante una condición lógica de CO/temperatura. No representa ventilación segura en instalación real.
- N3: LED convencional y buzzer señalan alarma por orden o condición local; prueba local completada parcialmente.
- Si ocurre falla o comportamiento inesperado, detener demostración y solicitar inspección; no modificar soldaduras mientras haya energía.

## 5. Factory reset (procedimiento previsto RF-02)

**PENDIENTE del servicio BeaglePlay.** El esquema exige un botón físico identificado `USR` que al mantenerse ≥5 s borre la configuración correspondiente, señalice el reset y regrese a bring-up. La acción real deberá:

1. Detectar y registrar pulsación validada de ≥5 s con API GPIO adecuada.
2. Poner salidas en estado seguro antes de tocar configuración.
3. Eliminar **solo** los datos previstos, no borrar archivos de sistema operativo ni claves ajenas.
4. Ejecutar reset/recomisionamiento Thread conforme al RCP efectivamente instalado.
5. Reiniciar el asistente y verificar que se puede realizar un nuevo bring-up.
6. Registrar fecha, logs, pantalla y verificador independiente.

No seguir esta receta sobre hardware sin revisar: es una **especificación de aceptación**, no una secuencia de comandos garantizada.

## 6. Mantenimiento y solución de problemas

| Síntoma | Comprobación sin peligros |
|---|---|
| Linux no detecta el puerto de Nodo 3 | Revisar `/dev/serial/by-id/`, `dmesg`, el cable USB, los permisos y la alimentación aislada |
| `idf.py` no encontrado | Activar el entorno con `. "$HOME/esp/esp-idf/export.sh"`; el monitor solo observa el firmware grabado |
| `MQ-7 implausible (0 mV)` | Revisar sensor y divisor con fuentes apagadas; no interpretar índice CO como ppm |
| LED N1 no enciende | Revisar 330 Ω, polaridad, continuidad del cátodo y COM/NC/NO con fuente apagada |
| Nodo sin telemetría en web | Revisar BeaglePlay/OTBR/CoAP al integrarlos; anuncios RF no equivalen a enlace operativo |
| L7805ACV muy caliente | Desconectar, revisar corriente y disipación; es regulador **lineal** de 12→5 V |

## 7. Evidencias de usabilidad por completar

- [ ] Fotografía de señalización de todos los controles.
- [ ] Video de un usuario no técnico realizando bring-up.
- [ ] Video de factory reset y nuevo bring-up.
- [ ] Capturas del panel web en estado normal, alarma y falla.
- [ ] Nombre, hora, duración, errores y responsable de verificación de PV-01/PV-02.
