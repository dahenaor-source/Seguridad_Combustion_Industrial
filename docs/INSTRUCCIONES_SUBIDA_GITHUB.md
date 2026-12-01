# Aplicación segura de la actualización documental en GitHub — Windows

**Destino:** `dahenaor-source/Seguridad_Combustion_Industrial` (rama principal `main`). **Este paquete contiene documentación y una foto previa de N3; no contiene ni cambia archivos de firmware `.c`.**

## 1. No sobrescribir trabajo reciente de compañeros

En PowerShell y con `git` disponible:

```powershell
cd C:\Users\danie\Seguridad_Combustion_Industrial
git status --short
git pull --ff-only origin main
```

Si `git status` muestra cambios de compañeros o `git pull` falla, **detenerse** y revisar antes de copiar. No usar `git reset --hard`, `git push --force` ni `git clean -fd`.

## 2. Aplicar paquete (si está guardado en Descargas)

```powershell
# Estando en la raíz del repositorio, NO dentro de firmware/nodo3_pasillo:
Expand-Archive -Path "$HOME\Downloads\TunnelSafe_Documentacion_2026-12-01.zip" -DestinationPath . -Force
```

Si se guardó en otra ruta, cambiar solo la ruta de `-Path`. Las rutas dentro del ZIP son relativas a raíz `README.md`, `docs/...` y `firmware/nodo*/README.md`.

## 3. Revisar antes de confirmar

```powershell
git status --short
git diff --check
git diff --stat
git diff -- README.md firmware/nodo1_tren_gas/README.md firmware/nodo2_horno/README.md firmware/nodo3_pasillo/README.md
```

Verificar que las contribuciones `.c`, CMake y demás archivos no se hayan modificado. Revisar los nombres de responsables y las fotos por incorporar antes de describir la entrega como completa.

## 4. Publicar sin forzar

```powershell
git add README.md docs/ firmware/nodo1_tren_gas/README.md firmware/nodo2_horno/README.md firmware/nodo3_pasillo/README.md
git commit -m "Unificar README y documentar ensayos de N1 y N3"
git push origin main
```

El `push` requiere permiso del usuario GitHub autenticado en Windows. La conexión que utilizó el asistente para revisar el repositorio tenía **solo lectura**, por lo que no pudo crear commits en GitHub por sí misma.

## 5. Después de adjuntar fotos y central

- Colocar fotografías en `docs/evidencias/fotos/` y corregir [índice](evidencias/INDICE_FOTOGRAFIAS.md) y pies de figura.
- Registrar código BeaglePlay en la carpeta que decidan los compañeros, y enlazar rutas efectivamente existentes.
- Rellenar [hoja de integración](REGISTRO_INTEGRACION_BEAGLEPLAY.md), [roles](ROLES_Y_APORTES.md) y firmas de [matriz](MATRIZ_DE_VERIFICACION.md).
- Adjuntar los chats reales exportados y el video, no solo sus planes o resúmenes.
- En pruebas cruzadas, verificar que quien implementa sea distinto de quien da visto bueno.
