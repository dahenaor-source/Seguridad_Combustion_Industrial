# Integración de la configuración Thread de la BeaglePlay — 04/12/2026

## Hallazgo y alcance

El portátil publicó `442253738e4610c1cf774ae0088bfd663d4c49e6` en `main`, con
35 pruebas Python, la prueba C del extractor y los tres proyectos ESP-IDF
compilados por el equipo. La BeaglePlay seguía en `integra/thread-mesh-central`,
commit `1bf46a89e0a703efeca466f2ee4ea03859f287a8`, con el árbol limpio.

La comparación remota confirmó un antecesor común `ee581b5`, un commit exclusivo
en `main` y ocho en la historia de `1bf46a8`. La rama de integración contiene:

- `secrets.json` local para el dataset de la central y `secret_dataset.h` locales
  para los nodos; el commit de integración documenta una rotación de la clave.
- Exclusiones Git para esos archivos y para `config.json`.
- CLI OpenThread, UART0 bloqueante y MACFILTER en N2/N3; N3 usa 0 dBm de banco.
- Una política que dejó el extractor exclusivamente bajo control local, de modo
  que cambiar el umbral web no ordenaba ese relé.
- Órdenes de alarma OFF: explica que la captura mostrara mensajes ausentes de
  los archivos de `main` inicialmente compartidos.

Cambiar directamente al commit `4422537` podía restaurar el dataset público
antiguo y romper la comunicación con los nodos de la red privada. Los binarios
compilados desde ese commit tampoco incorporan la clave privada actual.

Esta revisión incorpora selectivamente los ajustes de red y consola sobre
`4422537`, y conserva su diagnóstico ADC y arbitraje local OR remoto. No elimina
la rama de integración ni fusiona automáticamente sus políticas experimentales.
La rama remota ya tenía commits posteriores al `1bf46a8` reportado; sus registros
de evidencia siguen en esa rama y no se reinterpretan como pruebas de esta revisión.

### Decisiones de control conservadas

- N1 arranca cerrado y requiere rearme explícito; no se introduce reapertura
  automática que pueda cancelar una orden remota de corte.
- N2 mantiene `salida = local OR remota`, con ON/OFF de la central e histéresis.
- N3 mantiene el diagnóstico inmediato del ADC de `4422537`; los límites no se
  rebajan y no se agrega el debounce de otra revisión sin verificarlo en banco.
- Si falta o es inválido `secrets.json`, no se ejecuta ninguna orden de
  configuración de radio. El error permanece visible en el panel y la API;
  puede continuar el sondeo si la malla existente sigue disponible.

Identificadores nuevos: panel `diagnostico-nodos-r2-thread`, firmware
`SCI_DIAG_ADC_R2_THREAD`. Los archivos de ejemplo no contienen una clave usable.

## 1. Preparar el parche en el portátil Ubuntu

Dejar la sesión de la BeaglePlay en su rama actual. En otra terminal del portátil:

```bash
carpeta_descargas="$(xdg-user-dir DOWNLOAD)"
unzip "$carpeta_descargas/TunnelSafe_Compatibilidad_Malla_2026-12-04.zip" \
  -d "$HOME/TunnelSafe_Compatibilidad_Malla_2026-12-04"
PARCHE_MALLA_SCI="$HOME/TunnelSafe_Compatibilidad_Malla_2026-12-04/compatibilidad_malla.patch"
cd "$HOME/Seguridad_Combustion_Industrial"
git branch --show-current
git status --short
git log -1 --oneline
```

Se espera `main`, árbol limpio y `4422537`. El paquete es un complemento de ese
commit, no se aplica directamente sobre `integra/thread-mesh-central`.

```bash
git apply --check --index "$PARCHE_MALLA_SCI" &&
git apply --index "$PARCHE_MALLA_SCI" &&
git diff --cached --check
git diff --cached --stat
```

Si alguna comprobación falla, conservar el mensaje: no forzar ni copiar archivos
por encima de una versión distinta.

Pruebas en el entorno del portátil ya preparado:

```bash
"$HOME/.venvs/tunnelsafe-pruebas/bin/python" \
  -m unittest discover -s tests -p 'test_*.py' -v
cc -std=c11 -Wall -Wextra -Werror -pedantic \
  tests/test_extractor_control.c -o /tmp/tunnelsafe_test_extractor &&
/tmp/tunnelsafe_test_extractor
```

La batería de la revisión r2 incluye las 35 regresiones anteriores y pruebas de
validación del dataset, confidencialidad y generación de cabeceras. El archivo
`RESULTADOS_PRUEBAS.txt` del paquete contiene el total y la salida verificada.
No usa radio, relés, GPIO ni datos de red reales.

## 2. Transferir el dataset existente sin mostrarlo

En la **BeaglePlay**, todavía en su rama original, preparar una copia privada
legible por `camilo`. El original permanece en `beagleplay/central/secrets.json`.

```bash
cd /home/camilo/Seguridad_Combustion_Industrial
mkdir -p "$HOME/tunnelsafe-transferencia"
chmod 700 "$HOME/tunnelsafe-transferencia"
sudo install -m 600 -o "$(id -un)" -g "$(id -gn)" \
  beagleplay/central/secrets.json \
  "$HOME/tunnelsafe-transferencia/secrets.json"
```

Si el archivo no existe o hay error, detenerse y revisar esa instalación; no
generar una clave nueva ni copiar la plantilla como sustituto.

En el **portátil Ubuntu**:

```bash
mkdir -p "$HOME/.config/tunnelsafe"
chmod 700 "$HOME/.config/tunnelsafe"
scp camilo@192.168.7.2:tunnelsafe-transferencia/secrets.json \
  "$HOME/.config/tunnelsafe/secrets.json" &&
chmod 600 "$HOME/.config/tunnelsafe/secrets.json"
```

No pegar el JSON en chats, capturas o commits. El intercambio se hace por SSH
directamente entre los equipos. Crear las tres cabeceras:

```bash
cd "$HOME/Seguridad_Combustion_Industrial"
python3 tools/preparar_dataset_thread.py \
  --repo . --secrets "$HOME/.config/tunnelsafe/secrets.json"
git check-ignore \
  firmware/nodo1_tren_gas/main/secret_dataset.h \
  firmware/nodo2_horno/main/secret_dataset.h \
  firmware/nodo3_pasillo/main/secret_dataset.h
```

El generador valida todos los destinos antes de escribir, crea archivos de modo
600 y confirma las tres cabeceras sin imprimir claves. Si encuentra una cabecera
distinta, la conserva y termina con error: respaldarla y revisar su procedencia
antes de sustituirla. `git check-ignore` debe listar los tres archivos.

## 3. Reconstruir con CLI habilitada

Los `sdkconfig` creados anteriormente pueden conservar `CONFIG_OPENTHREAD_CLI=n`
aunque cambien los defaults. Respaldarlos fuera del repositorio y regenerarlos
con la configuración de esta revisión. No hace falta conectar los ESP32.

```bash
cd "$HOME/Seguridad_Combustion_Industrial"
. "$HOME/esp/esp-idf/export.sh"
RESPALDO_SDK_SCI="$HOME/respaldo-sdkconfig-sci-$(date +%Y%m%d-%H%M%S)"
mkdir -m 700 "$RESPALDO_SDK_SCI"
for nodo_sci in nodo1_tren_gas nodo2_horno nodo3_pasillo; do
    if [ -f "firmware/$nodo_sci/sdkconfig" ]; then
        cp "firmware/$nodo_sci/sdkconfig" "$RESPALDO_SDK_SCI/$nodo_sci.sdkconfig"
    fi
done
```

Compilar cada nodo; `set-target` regenera configuración y limpia su build, pero
no borra ni programa la placa. El respaldo anterior conserva las opciones previas.

```bash
set -o pipefail
for nodo_sci in nodo2_horno nodo1_tren_gas nodo3_pasillo; do
    idf.py -C "firmware/$nodo_sci" set-target esp32c6 || break
    idf.py -C "firmware/$nodo_sci" build 2>&1 \
      | tee "$HOME/compilacion-r2-$nodo_sci.log" || break
done
```

Los tres deben terminar con `Project build complete`. Si aparece un error,
resolverlo antes de grabar. Los `.bin` contienen la configuración privada y
permanecen en `build/`, excluido de Git; no adjuntarlos públicamente.

## 4. Publicar el complemento desde el portátil

El parche ya está preparado en el índice. Comprobar que la lista solo contiene
código, plantillas `.example`, pruebas y documentación; no secretos reales.

```bash
git diff --cached --check
git diff --cached --name-only
git diff --cached --stat
```

Tras completar las tres compilaciones:

```bash
git diff --cached --check &&
git commit -m "fix: conservar dataset privado y compatibilidad de malla Thread" &&
git push origin main
git status
git log -1 --oneline
```

Conservar el nuevo hash. No requiere PR si la cuenta conserva permiso de push.

## 5. Pasar la BeaglePlay a la versión integrada

Primero, desde la **BeaglePlay**, mantener el respaldo de `beagleplay/central`
ya realizado, que incluye `config.json` y `secrets.json`. La rama local
`integra/thread-mesh-central` conserva el commit anterior y no se borra.
Ejecutar la actualización en banco, sin combustible abierto. Si aún no se creó
ese respaldo, hacerlo antes de cambiar de rama:

```bash
RESPALDO_SCI="$HOME/respaldo-central-sci-$(date +%Y%m%d-%H%M%S)"
mkdir -m 700 "$RESPALDO_SCI" &&
sudo cp -a /home/camilo/Seguridad_Combustion_Industrial/beagleplay/central "$RESPALDO_SCI/"
```

```bash
cd /home/camilo/Seguridad_Combustion_Industrial
git status --short
git fetch origin main
git log -1 --oneline origin/main
git show origin/main:beagleplay/central/web.py | sed -n '/^REVISION_PANEL =/p'
```

Debe verse el nuevo commit y `diagnostico-nodos-r2-thread`. Con el árbol limpio,
cambiar de rama durante una parada breve de la central; `ot-daemon` continúa.

```bash
sudo systemctl stop central-sci.service &&
git switch main &&
git merge --ff-only origin/main
```

`git switch main` puede crear la rama local siguiendo `origin/main` si todavía
no existía. Si Git indica divergencia u otro error, no forzar: conservar la
salida para resolverla. El servicio está detenido hasta el siguiente arranque.

Validar el archivo privado sin mostrar su contenido ni modificar la radio:

```bash
cd /home/camilo/Seguridad_Combustion_Industrial/beagleplay/central
sudo /usr/bin/python3 -c 'import thread_mesh; thread_mesh._cargar_dataset_hex(); print("Dataset local valido")'
```

Solo después de una validación correcta:

```bash
sudo timedatectl set-timezone America/Bogota &&
sudo systemctl start central-sci.service
sudo systemctl status central-sci.service --no-pager --full
sudo journalctl -u central-sci.service -n 60 --no-pager
curl -fsS http://127.0.0.1:8080/api/estado | python3 -m json.tool
```

Esperar revisión `diagnostico-nodos-r2-thread`, zona `America/Bogota`, control
`operativo` y `error_configuracion_malla` vacío. Repetir la consulta tras unos
segundos: `updated` debe avanzar. Desde Ubuntu abrir
<http://192.168.7.2:8080/>. Un servicio activo no acredita la actuación física.

Si el arranque de la nueva central falla antes de grabar los nodos, se puede
volver al código previo conservado, con el árbol sin modificaciones:

```bash
cd /home/camilo/Seguridad_Combustion_Industrial
sudo systemctl stop central-sci.service &&
git switch integra/thread-mesh-central &&
sudo systemctl start central-sci.service
```

El diagnóstico del fallo debe resolverse antes de continuar el despliegue.

## 6. Grabar y comprobar los nodos

Identificar en el portátil el USB de cada nodo con `/dev/serial/by-id/`; usar el
proyecto correspondiente. El ESP32 conectado a la BeaglePlay como RCP tiene otro
firmware y no se programa con los proyectos de sensores.

Al arrancar cada nodo se debe observar `Firmware SCI_DIAG_ADC_R2_THREAD`.
Después verificar red, diagnóstico ADC y actuación. Las políticas locales y
límites son los indicados en los README de cada nodo. Los problemas de alimentación
del MQ-6 y las lecturas bajas del MQ-7 requieren medición; integrar la red no los
da por resueltos. No usar llama ni liberar gas para verificar lógica de software.

## Fuentes y trazabilidad

- [Commit desplegado en BeaglePlay: 1bf46a8](https://github.com/dahenaor-source/Seguridad_Combustion_Industrial/commit/1bf46a89e0a703efeca466f2ee4ea03859f287a8).
- [Integración de secretos, CLI y UART: c1646a8](https://github.com/dahenaor-source/Seguridad_Combustion_Industrial/commit/c1646a8800661082fbd2e2e177057dd9d1d3e0a7).
- [Corrección de control publicada: 4422537](https://github.com/dahenaor-source/Seguridad_Combustion_Industrial/commit/442253738e4610c1cf774ae0088bfd663d4c49e6).
- [Tipos TLV y API de dataset de OpenThread](https://openthread.io/reference/group/api-operational-dataset).

La revisión y sus pruebas de regresión fueron preparadas con asistencia de IA.
Se verificaron comparando los commits reales y con pruebas automatizadas sin
hardware. La configuración privada no se proporcionó a la IA. La compilación
ESP-IDF de r2 y el ensayo físico quedan a cargo del equipo y deben registrarse
antes de declarar aprobada la integración.
