# Reporte de roles, actividades y aportes — TunnelSafe Mesh

**Fecha de corte:** 30/11/2026. **Objetivo:** evidencia individual y verificación cruzada pedida por el curso. No inventar nombres, horas ni commits. Sustituir I1/I2/I3 por los nombres del equipo y los commits realmente atribuibles, antes de entregar.

## 1. Asignación de responsabilidades

| Identificador | Nombre / GitHub (por completar) | Responsabilidad principal | Aporte verificable hasta este corte | Evidencia adicional necesaria |
|---|---|---|---|---|
| **I1** | **[Nombre y usuario]** | SBC BeaglePlay: Linux C++17, red OTBR, bring-up, factory reset, recursos `/proc`/`/sys` | Funcionalidades diseñadas en especificación; **código y demostración BeaglePlay no incorporados a la rama revisada** | commit(s), consola systemd, UI, reset y datos de uso CPU/RAM/red |
| **I2** | **[Nombre y usuario]** | Firmware ESP32-C6, OpenThread, ADC/I²C, CoAP/CBOR, lógica de alarma/corte/extracción | En repo se encuentran tres firmwares `nodo1_tren_gas.c`, `nodo2_horno.c`, `nodo3_pasillo.c`. Autoría personal precisa aún por corroborar con Git | commits propios, compilación, pruebas en placa, explicación del firmware |
| **I3** | **[Nombre y usuario]** | Montaje, baquelitas, cables, actuadores, LEDs/buzzer, carcasa, evidencias, documentación y QA | Ensayos eléctricos comunicados de N1 y funcionamiento físico N3; fotos y registro de diagnóstico | fotos, video, modelo de multímetro, firmas, comprobación eléctrica final, carcasa |

> La asignación anterior deriva del reparto documental, no prueba que una persona particular ejecutó cada actividad. **Completar nombres reales y fechas** antes de cerrar la entrega.

## 2. Historial relevante del repositorio (autoría por verificar en Git)

| Fecha UTC | Commit abreviado | Tema descrito por el commit | Archivo(s) / control |
|---|---|---|---|
| 2026-11-25 | `12bf5c8` | Alta de firmware Nodo 3: MQ-7, buzzer, LED y CoAP | `firmware/nodo3_pasillo/` |
| 2026-11-25 | `e4027b6` | Parpadeo rápido y documentación arquitectura/canales/compilación | `firmware/nodo3_pasillo/`, `docs/` |
| 2026-11-26 | `b144a4e` | Umbrales y filtro Nodo 1 | `firmware/nodo1_tren_gas/` |
| 2026-11-27 | `8da097b` | Calibración experimental Nodo 2 | `firmware/nodo2_horno/` |
| 2026-11-27 | `0254ff6` | Sustitución de BME680 por BMP180 en Nodo 2 | `firmware/nodo2_horno/`, `docs/` |

Consultar `git log --format="%h | %ad | %an <%ae> | %s" --date=short` para identificar autores y `git show --stat <SHA>` para atribuir cambios reales.

## 3. Verificación cruzada propuesta

| Módulo | Implementador por rol | Verificador previsto (distinto) | Estado |
|---|---|---|---|
| Bring-up y reset BeaglePlay | I1 | I3 / I2 respectivamente | pendiente |
| Red y firmware ESP32-C6 | I2 | I1 o I3 según prueba | Nodo 3 prueba observada, firma cruzada pendiente |
| Ensamble Nodo 1, Nodo 3 | I3 | I2 o I1 | algunas mediciones/alarma observadas, repetición pendiente |
| Web y carcasa | I3 con apoyo I1 | I1 / I2 | pendiente |
| Prueba integral SBC–nodos | I1 e I2 | I3 | pendiente |

## 4. Planilla individual para completar

```text
Nombre / GitHub:
Rol:
Periodo de trabajo:
Actividades ejecutadas (3–8):
Archivos/commits propios:
Pruebas realizadas (IDs matriz):
Pruebas verificadas para otros miembros:
Instrumentos utilizados:
Problemas resueltos:
Horas dedicadas (si la rúbrica lo exige):
Capturas, fotos, enlaces o actas:
Firma y fecha:
```

La evaluación requiere evidencia del aporte personal; no convertir una contribución grupal en autoría individual sin respaldo. Consultar [MATRIZ_DE_VERIFICACION.md](MATRIZ_DE_VERIFICACION.md).
