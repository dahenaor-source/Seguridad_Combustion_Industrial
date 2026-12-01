# Gestión de canal Thread — Seguridad de Combustión Industrial

**Versión 30/11/2026.** La implementación ESP32-C6 presente en el repo fija **canal 25 (2475 MHz)** durante desarrollo mediante `otLinkSetChannel(ot, 25)`. La BeaglePlay todavía **no ha demostrado** un servicio de selección automática ni una red integrada con los tres nodos.

## 1. Por qué canal 25 en banco

Thread usa IEEE 802.15.4 a 2,4 GHz y puede compartir espectro con Wi-Fi. Elegir canal 25 como valor inicial facilita reproducir pruebas y disminuir, según el entorno, interferencias de algunas redes Wi-Fi. La calidad real del enlace **depende de una exploración del espacio RF** y no puede garantizarse por el número de canal.

## 2. Diferencia entre anuncios y red establecida

Durante el ensayo serial previo del Nodo 3 se observaron mensajes de OpenThread `Send Advertisement`, `Sent IPv6 UDP msg` y `Send Announce on channel 13/14`. Estas líneas indican actividad de protocolo, pero **no demuestran que el canal operativo del nodo haya pasado a 13/14**, ni que exista enlace con BeaglePlay. Para demostrar comunicación se requiere conocer estado de rol, dataset activo, vecinos, contadores y un intercambio de datos con destino.

## 3. Selección dinámica — diseño pendiente

La arquitectura propone que **una sola entidad coordinadora (la central/Border Router)** mida la energía en canales compatibles, seleccione un canal apropiado y distribuya el dataset Thread. Los ESP32-C6 deben unirse mediante un proceso de commissioning válido y mantener la misma red/canal. No debe permitirse que cada nodo seleccione un canal arbitrario de manera independiente.

Pasos futuros de verificación:

1. Registrar parámetros de BeaglePlay/OTBR y el RCP real; verificar soporte de scan/Spinel.
2. Ejecutar Energy Scan con la herramienta disponible en ese hardware, registrar tabla por canal y decidir criterio de selección.
3. Crear dataset de red en Border Router y comisionar los tres nodos.
4. Registrar `ot-ctl state`, vecinos/ruta, IPv6 y paquetes de `/env/air` desde SBC.
5. Forzar caída de un router **con una topología que tenga ruta alternativa** y medir reconvergencia.
6. Registrar resultados e instrumentos en PV-06/PV-12.

## 4. Estado de validación

| Prueba | Estado |
|---|---|
| Código de nodo con canal inicial 25 | Presente en repositorio |
| Actividad OpenThread de Nodo 3 por serial | Observada el 30/11 |
| Confirmación de enlace 3 nodos ↔ BeaglePlay | Pendiente |
| Energy Scan automático de BeaglePlay | Pendiente |
| Convergencia ≤8 s bajo topología redundante | Pendiente |
| Tráfico CoAP autenticado y cifrado | Pendiente |

**No marcar como completado** el proceso de red sin los logs de intercambio real, versión de software, fecha, topología y firma del verificador independiente.
