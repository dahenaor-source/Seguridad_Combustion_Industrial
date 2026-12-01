# Plan de entrega y lista de cierre

**Lunes 30/11/2026:** fecha de corte. **Martes 01/12/2026:** documentación para la asignatura. **Viernes 04/12/2026:** demostración/integración del proyecto.

## Entrega documental — martes 1 de diciembre

| Rubro | Archivo esperado | Estado del paquete | Acción final del equipo |
|---|---|---|---|
| Descripción del sistema | `README.md`, `docs/ARQUITECTURA.md` | Preparado, revisado con firmware actual | Adjuntar fotos del montaje final |
| Requerimientos | `docs/REQUERIMIENTOS.md` | Preparado con RF/RNF y restricciones | Verificar lo que realmente implementará BeaglePlay |
| Matriz (unitarias/integración, bring-up/reset) | `docs/MATRIZ_DE_VERIFICACION.md` | Preparada, marca pendientes | Completar responsables, capturas y firmas |
| Código GitHub | carpetas `firmware/nodo*`, próxima carpeta BeaglePlay | Firmware ESP presente en `main`; no cambiado | Compañeros incorporan central; registrar commit |
| Roles y actividades | `docs/ROLES_Y_APORTES.md` | Plantilla con actividades verificables | Completar **nombres**, usuarios, fechas y commits |
| IA, chats y verificación | `docs/USO_IA.md`, `docs/ia/RESULTADOS_CHATS.md` | Declaración y resumen preparados | Exportar chats completos (peticiones y respuestas), firma |
| Manual bring-up/reset | `docs/MANUAL_USUARIO.md` | Especificación; operación SBC pendiente | Ensayar por persona no experta cuando esté lista |
| Evidencias N1 y N3 | `docs/evidencias/` | Mediciones/serial documentados | Añadir fotos recientes y firmar resultados |
| Video | `docs/GUIA_VIDEO.md` | Guion y lista de tomas | Grabar video al finalizar integración |
| Carcasa | fotos / PV-14 | Pendiente validación | Fotografía y fijación del prototipo |

## Ruta crítica — martes 1 a viernes 4

| Fecha | Trabajo | Criterio de salida |
|---|---|---|
| Martes 01 | Fusionar documentación y fotos, completar autores/roles, mostrar estado real | Los Markdown enlazan correctamente y los pendientes están visibles |
| Miércoles 02 | Incorporar código BeaglePlay, comprobar compilación nativa, RCP/Thread y primera telemetría | `GET /env/air` desde central con evidencia de paquete |
| Jueves 03 | Bring-up, factory reset, web/5 LEDs, instrumentación y pruebas cruzadas | PV-01/02/06/08/09/12 documentados según resultado, sin simular éxito |
| Viernes 04 | Montaje/carcasa final, video, demostración e inspección de seguridad | Foto/video y matriz con resultados verificados; repo en commit registrado |

Las fechas son **propuesta de trabajo**, no compromisos automatizados ni trabajos realizados.

## Bloqueos críticos

1. **BeaglePlay/OTBR y comunicación SBC–MCU** no están en el snapshot de `main` revisado.
2. **Nodo 1:** el firmware habla de electroválvula real, pero la maqueta usa LEDs; la etapa GPIO4→IN, aislamiento 5V/3V3 y salida del L7805 requieren comprobación de seguridad.
3. **Nodo 3:** buzzer real 5V necesita verificación de corriente/driver; su prueba local observada no cubre CoAP remoto.
4. **Responsabilidades:** faltan nombres completos, verificador independiente y enlace a commits por persona.
5. **Fotos y video:** el registro de imágenes debe enlazar archivos reales; no marcar completado al no estar disponible un fichero para Git.
6. **Seguridad/criptografía:** aún sin evidencia de rechazo de paquete no autenticado.

## Para hacer `git push` sin sobrescribir aportes de compañeros

```bash
cd "$HOME/Seguridad_Combustion_Industrial"  # ajustar a la ruta real en Linux
git status --short
git pull --ff-only origin main
# Copiar sobre el repositorio solo los archivos de este paquete documental;
# NO sustituir archivos .c ni eliminar contribuciones nuevas de compañeros.
git diff --stat
git diff -- README.md firmware/nodo1_tren_gas/README.md
# Revisar rutas reales y luego:
git add README.md docs firmware/nodo1_tren_gas/README.md firmware/nodo2_horno/README.md firmware/nodo3_pasillo/README.md
git commit -m "Unificar documentacion TunnelSafe y registrar pruebas N1 N3"
git push origin main
```

**Nota:** si `git pull --ff-only` falla, detenerse y revisar cambios en vez de forzar. Confirmar en `git status` que solo se añadieron o editaron documentos; no registrar ni sobrescribir cambios `.c` de compañeros.
