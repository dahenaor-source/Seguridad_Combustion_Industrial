# Actualización segura de la documentación en Git (GNU/Linux)

Repositorio: `dahenaor-source/Seguridad_Combustion_Industrial`, rama `main`.

**Estado:** el paquete de documentación original del 01/12 ya fue publicado en commit `0e2b081`. Este documento describe el flujo genérico para posteriores modificaciones y **no constituye evidencia de compilación o ejecución de firmware**.

## 1. Sincronizar sin perder cambios

```bash
cd "$HOME/Seguridad_Combustion_Industrial"  # adaptar a ubicación real
git status --short
git pull --ff-only origin main
```

Si hay modificaciones locales o falla la actualización, revisar el conflicto: **no usar** `git reset --hard`, `git clean -fd` ni `git push --force`.

## 2. Revisar qué archivos cambiaron

```bash
git status --short
git diff --check
git diff --stat
git diff -- README.md docs/ firmware/nodo1_tren_gas/README.md \
  firmware/nodo2_horno/README.md firmware/nodo3_pasillo/README.md
```

Los README y documentación pueden actualizarse sin modificar los `.c`, archivos CMake o `sdkconfig.defaults`. Conservar cualquier nueva contribución de compañeros.

## 3. Registrar cambios documentales y subirlos

```bash
git add README.md docs/ firmware/nodo1_tren_gas/README.md \
  firmware/nodo2_horno/README.md firmware/nodo3_pasillo/README.md
git diff --cached --check
git diff --cached --stat
git commit -m "docs: mantener documentacion Linux y pruebas verificables"
git push origin main
git status --short
```

**Advertencia:** solo ejecutar `git commit` si se han revisado todos los cambios preparados. Si `push` es rechazado porque compañeros actualizaron `main`, sincronizar e integrar sin forzar.

## 4. Incorporación de evidencias y BeaglePlay

- Conservar sin reescritura los logs históricos de los ensayos y su plataforma de origen.
- Añadir fotos verificables en `docs/evidencias/fotos/` y actualizar los pies de figura.
- Integrar código real de BeaglePlay y enlazar rutas verificadas en `docs/REGISTRO_INTEGRACION_BEAGLEPLAY.md`.
- Registrar responsable que implementa y persona distinta que verifica en la matriz; completar roles, uso de IA y video final.
