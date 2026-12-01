# Índice de evidencias fotográficas — TunnelSafe Mesh

**Corte:** 30/11/2026. Esta tabla separa imágenes copiadas al paquete de fotos anunciadas/mostradas en la conversación, que deben guardarse como **archivos reales** antes de enlazarlas en GitHub. No considerar una miniatura dentro de una conversación como archivo del repositorio.

## 1. Imagen disponible en el paquete

| ID | Archivo | Lo que se distingue | Qué NO demuestra |
|---|---|---|---|
| F-00 | [N3_montaje_USB_previo_2026-11-30.webp](fotos/N3_montaje_USB_previo_2026-11-30.webp) | Baquelita de N3 con ESP32-C6 alimentada por USB, elementos de alarma y sensor | No demuestra serial, disparo de alarma, corriente del buzzer ni cumplimiento de requisitos industriales |

![Montaje previo Nodo 3 por USB](fotos/N3_montaje_USB_previo_2026-11-30.webp)

*Figura F-00. Fotografía disponible de montaje del Nodo 3, tomada de una imagen suministrada anteriormente en esta misma conversación. La imagen demuestra apariencia del montaje, no su respuesta funcional.*

## 2. Nueve imágenes recientes mostradas en la conversación — por incorporar

El equipo suministró nueve imágenes en el mensaje de documentación del 30/11. Al preparar este paquete, **esas imágenes no aparecían en el contenedor como archivos independientes**, por lo que no se copiaron ni se inventaron nombres de imagen asociados a contenido no comprobado. Guardarlas con nombres únicos y asignar los siguientes ID después de una inspección visual:

| Archivo sugerido | Imagen a seleccionar al inspeccionar | Evidencia que puede respaldar | Estado |
|---|---|---|---|
| `F01_conjunto_tres_nodos.jpg` | Vista conjunta del sistema montado | Presencia física N1+N2+N3; no interconexión validada | **Pendiente de archivo** |
| `F02_nodo1_frontal.jpg` | Vista superior/fija de N1 | ESP32, sensor, relé, dos pilotos | Pendiente |
| `F03_nodo1_inferior.jpg` | Vista soldaduras de N1 | Conexiones de alimentación y LED (requiere multímetro) | Pendiente |
| `F04_nodo1_pilotos.jpg` | Pilotos simuladores de válvula | Estados de relé con evidencia de momento | Pendiente |
| `F05_nodo2_frontal.jpg` | Vista de N2 | Sensor MQ-7, BMP180, relé, ventilador | Pendiente |
| `F06_nodo2_funcionamiento.jpg` | Extractor en funcionamiento | Acción del actuador si captura/registro coincide | Pendiente |
| `F07_nodo3_frontal.jpg` | Vista de N3 | Sensor, LED convencional, buzzer y USB | Pendiente |
| `F08_nodo3_alarma.jpg` | LED de N3 encendido durante falla | Correlación visual con `falla=1`, si capturado al mismo tiempo | Pendiente |
| `F09_monitor_serial_nodo3.png` | Captura del monitor serie (entorno histórico indicado en registro) | Logs de detección/reconexión, OpenThread | Pendiente |

**No se asignó ciegamente una de las nueve imágenes a una figura**: el editor final debe ver cada imagen, confirmar nodo/fecha/estado y sustituir los archivos sugeridos por los reales. Si alguna imagen muestra un paso diferente, renombrarla y corregir pie de figura. Una foto de un nodo encendido **no** demuestra datos válidos de sensor ni comunicación entre equipos.

## 3. Pie de figura y checklist antes de Git

```text
Figura F-XX. [Nombre y función del nodo]. [Estado físico concreto visible].
Fecha: [YYYY-MM-DD]. Fotografía por: [Nombre].
Prueba relacionada: PV-XX. Evento/log coincidente: [ruta del registro y hora].
Limitación: [qué no se puede concluir de esta sola imagen].
```

- [ ] Copiar las fotos con nombres claros a `docs/evidencias/fotos/`.
- [ ] Verificar que cada ruta de Markdown corresponda a un fichero real.
- [ ] Revisar que no aparezcan rostros/documentos/personales sin permiso.
- [ ] Insertar una foto general en `README.md` solo cuando exista la ruta.
- [ ] Adjuntar vídeo corto de la baliza N3 junto a logs `falla=1` y luego `falla=0`.
- [ ] Fotografiar carcasa final, conexiones/cableado y vista de BeaglePlay.
