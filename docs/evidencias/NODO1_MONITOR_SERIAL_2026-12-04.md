# Nodo 1 — registro de monitor y arranque seguro (04/12/2026)

**Fuente:** texto completo del monitor serie aportado por el operador; conservado en [NODO1_MONITOR_SERIAL_2026-12-04.txt](NODO1_MONITOR_SERIAL_2026-12-04.txt). **Puerto:** `/dev/ttyACM1`; 115200 baudios; ESP-IDF Monitor 1.11.0. El arranque identifica ESP-IDF 5.4.1 y la app `5cb2ffd`.

## Observaciones del log

- Al iniciar, el firmware anunció `Valvula ABIERTA` y `gas=0.0% valvula=ABIERTA falla=0`.
- A los 2.597 s registró `MQ-6 implausible (25 mV) x3 -> sonda desconectada`. El límite inferior de plausibilidad del firmware es 50 mV.
- Inmediatamente después registró `Sonda en falla -> CORTE preventivo` y `Valvula CERRADA`; el estado se mantuvo `CERRADA`, con `gas=0.0%` y `falla=1`, durante el resto del fragmento.
- Esta secuencia explica una transición verde→rojo **durante el arranque**. El operador confirmó después que mover el jack reinicia el nodo; el log no captura el movimiento mismo ni localiza la interrupción eléctrica.
- El nodo restauró el dataset y se unió a Thread como `child`. También recibió datagramas dirigidos a CoAP/5683 y respondió, pero el fragmento no identifica el recurso ni demuestra una orden `/act/cutoff` de la central.

## Diferencia de firmware y diagnóstico

El monitor avisa `Checksum mismatch between flashed and built applications`; por tanto, el ELF local usado por el monitor no coincide con la app grabada. La app en la placa indica `5cb2ffd`, mientras que el entorno de monitor invocó herramientas de ESP-IDF 6.2 y el binario indica ESP-IDF 5.4.1. No atribuir símbolos o estado compilado local al binario físico sin reconciliar esa diferencia.

Se corrigió en el árbol de trabajo el arranque de la válvula simulada para iniciar cerrada y mantenerla así hasta obtener una lectura válida del MQ-6. El cambio queda **pendiente de compilación y prueba física**. Aún se necesita medir la salida del regulador de 5 V bajo carga y la señal analógica del sensor para explicar los 25 mV; el log no es una medición de alimentación.

**Conclusión:** el operador confirma que mover el jack reinicia el nodo, y el monitor muestra que cada arranque puede cambiar de abierta a cerrada al detectar la lectura inválida. La causa eléctrica del reinicio no está aislada. La falla de sensor sí quedó registrada como lectura analógica inválida. No se observó una transición causada por una orden remota.

## Aclaración del operador (04/12/2026)

El operador confirma que mover el jack reinicia el Nodo 1. También informa que, estable con alimentación por jack, el LED verde permanece encendido; alimentado solo por USB al PC, permanece cerrado. Esto concuerda con el log USB: señal MQ-6 de 25 mV y corte por falla. La diferencia entre jack y USB podría deberse a que el jack alimenta los periféricos/sensor y USB solo la placa, pero no se midieron esos rieles. Falta revisar el contacto del jack y medir entrada/salida del L7805 bajo carga para localizar la interrupción.

El cambio local de firmware para arrancar cerrado y esperar una lectura válida debe conservar ambos comportamientos estables: abrir cuando el sensor tenga lectura válida en la alimentación de jack y permanecer cerrado si USB solo deja el sensor sin lectura válida. Está pendiente compilarlo y confirmarlo en la placa.

## Medición eléctrica reportada (04/12/2026)

El operador confirmó continuidad en las dos conexiones verificadas y midió **12 V en la entrada** y **5 V en la salida del L7805**. Ninguno de esos valores cambió al mover el jack. Esto descarta una caída sostenida que el multímetro pudiera observar en esos puntos durante esa prueba, pero no descarta una interrupción muy breve, un problema de masa/riel de 3,3 V ni una falla en un punto distinto. No se informó el modelo del multímetro, los valores con más precisión ni el resultado de medir 3,3 V y AO del MQ-6.
