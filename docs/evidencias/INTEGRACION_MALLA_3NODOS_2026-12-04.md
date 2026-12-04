# Registro — Integración de la malla con los 3 nodos y la central (04/12/2026)

> **NOTA DE ACTUALIZACIÓN (reconciliación en `main`).** Este registro describe una
> iteración previa en la que el extractor del Nodo 2 quedó bajo control **solo local**
> ("Opción A", commit `1bf46a8`) para eliminar un parpadeo. En la reconciliación final
> sobre `main` el equipo adoptó una solución distinta y más completa: el extractor usa
> **`salida = local OR remota`** (la central sí ordena, sin perder la autonomía local),
> resuelta en `extractor_control.h` con pruebas unitarias. Las observaciones de banco de
> este documento (CO del MQ-7, BMP180, mensajería de emergencia) siguen siendo válidas;
> solo cambió la política de control del extractor. Ver `docs/INTEGRACION_RAMA_THREAD.md`
> y `docs/DIAGNOSTICO_NODOS_Y_PANEL.md` para el diseño vigente.

**Rama probada:** `integra/thread-mesh-central`.
**Commits en banco:** `0c05976` (alarma por sobretemperatura) y `1bf46a8` (extractor del Nodo 2 gobernado solo por lógica local).
**Responsable de implementación/ejecución:** David Henao / Juan Camilo Giraldo.
**Verificador independiente:** pendiente de firma.
**Instrumentos:** monitor serie ESP-IDF a 115200 bps (`idf.py monitor`), consola de la central (`journalctl`/log del demonio), observación física de LED, relé, baliza y buzzer.
**Condición:** nodos energizados por USB; estímulo de gas con encendedor sin llama (fuga simulada), sin liberar combustible ni generar CO en recinto ocupado.

> Nivel de todos los resultados: **OBS-P** (observado/referido, pendiente de repetición cruzada y firma de verificador distinto del implementador). Este registro documenta el estado alcanzado durante la sesión de integración; no sustituye la matriz ni declara pruebas no ejecutadas.

## 1. Alcance de la sesión

Objetivo: validar en placa los tres nodos con el firmware integrado (`integra/thread-mesh-central`)
junto con la central BeaglePlay, resolver el parpadeo del extractor del Nodo 2 y dejar la
mensajería de emergencia entre nodos operando a través de la central.

La integración (rama `fix/thread-mesh` del compañero + central Python de `main`) ya estaba
resuelta y con la network key Thread rotada/oculta en sesiones previas. Esta sesión se centró en
el comportamiento end-to-end sobre la placa.

## 2. Resultados por nodo

### 2.1 Nodo 3 — pasillo (baliza + buzzer)

- **OBS-P.** La baliza y el buzzer se activan al alcanzar el índice de CO local (observado a 45 %)
  y **se apagan al normalizarse** la condición. La central también ordena la alarma remota
  (se observó `rem=1` en el nodo) y el apagado siguió a la normalización.
- Confirma el arreglo de la actuación simétrica (commit `bcb5067`): los actuadores ya **apagan**
  cuando cesa la condición, no solo encienden.

### 2.2 Nodo 2 — horno/chimenea (extractor + alarma)

- **OBS-P.** El índice de CO del MQ-7 **sube de forma limpia** con el estímulo (registro serial:
  1 % → 4,2 → 8,6 → 11,6 → 14 → 17,2 %), con `falla=0` estable. El BMP180 lee temperatura real.
- **Parpadeo del extractor diagnosticado y corregido.** En el log aparecía
  `Extractor ENCENDIDO` seguido ~3 s después de `Extractor APAGADO`, con un doble apagado en el
  mismo instante. Causa: **conflicto de doble dueño del relé**. La central enviaba
  `/act/extractor=1` cuando el CO cruzaba el umbral, pero para cuando la lógica local del nodo
  reevaluaba (cada 1 s) el CO ya había bajado por debajo de su umbral de apagado (histéresis
  18 % ON / 12 % OFF) y lo apagaba; la central y el nodo se disputaban el relé.
- **Corrección aplicada (commit `1bf46a8`, "Opción A"):** el extractor pasa a estar gobernado
  **en exclusiva por la lógica local del nodo** (RF-07, autonomía). La central **ya no envía**
  `/act/extractor`; solo lee y muestra el estado `x` que el nodo reporta en `/env/air`.
- **Propagación de alarma por sobretemperatura (commit `0c05976`):** antes, la sobretemperatura
  del horno encendía el extractor pero **no** propagaba la alarma al resto de la malla (no entraba
  en `hay_alarma`). Ahora la central dispara la alarma de evacuación al Nodo 3 y el LED `ALARMA`
  también por temperatura, no solo por CO/gas.
- **OBS-P de mensajería entre nodos:** al entrar el Nodo 2 en emergencia (por CO o por
  temperatura), **el Nodo 3 pita** (buzzer + baliza) vía la central. Comunicación de emergencia
  Nodo 2 ↔ Nodo 3 observada.
- **Observación sobre el extractor:** con la Opción A, el relé del extractor enciende cuando el
  CO local alcanza ≥ 18 % (o temp ≥ 60 °C). Si el estímulo no cruza el 18 %, el extractor **no**
  enciende y ese comportamiento es el esperado por diseño. Queda **pendiente** registrar el valor
  de CO alcanzado en la prueba de conmutación física del relé para cerrar PV-04B de forma cruzada.

### 2.3 Nodo 1 — tren de gas (válvula)

- **Conexión a la malla resuelta.** El Nodo 1 no se unía a la red tras la rotación de la key.
  Causa: **credenciales viejas persistidas en NVS**. Tras `idf.py erase-flash` + reflash con el
  firmware de la rama integrada, el nodo pasó `detached → child → router` (RLOC 0x8000) y **la
  central lo sondea y recibe respuesta** a `GET /env/air` (observado en el log, peticiones desde
  el leader 0xa400 al nodo). Nivel **OBS-P**.
- **Mensajería de emergencia OBS-P:** al inyectar gas al Nodo 1, **se activan el buzzer del
  Nodo 3 y el Nodo 2** vía la central, lo que indica que la central ve gas alto en el Nodo 1 y
  propaga la alarma de evacuación (umbral de alerta 28 %).
- **Incidencia abierta — la válvula no cierra en el estímulo observado.** La electroválvula
  (simulada con LED verde/rojo) permaneció **abierta** durante el estímulo que sí hizo sonar la
  alarma. Dos factores identificados en el registro serial:
  1. **Umbral de corte vs. de alerta.** El corte de la válvula (local y de la central) exige
     **gas ≥ 35 %** (`UMBRAL_GAS_CORTE`), mientras que la alarma de evacuación salta antes, a
     **28 %** (`UMBRAL_GAS_ALERTA`). Es coherente que suene todo sin que la válvula cierre si el
     índice se queda entre 28 % y 35 %.
  2. **Lecturas del MQ-6 bajas/intermitentes.** El sensor subió a ~11–16 % y volvió a reposo
     con lecturas **implausibles de 26–39 mV** (por debajo del mínimo de plausibilidad
     `MV_MIN_VALIDO = 50 mV`), lo que el firmware interpreta correctamente como *sonda en falla*
     y ejecuta el **corte preventivo** (fail-safe), reabriendo al recuperar lectura válida. El
     nodo llevaba > 3 min encendido, de modo que no es solo precalentamiento; se sospecha
     **alimentación de 5 V insuficiente/inestable o conexión floja** del MQ-6 (el calefactor
     consume ~150 mA).
- **Pendiente de medición:** (a) valor máximo de `gas=X%` alcanzado al inyectar gas, para
  distinguir "no llega a 35 %" (comportamiento por diseño) de un fallo de conmutación; (b) medir
  con multímetro VH/VCC del MQ-6 (debe ser 5,0 V estables). No se modifica firmware hasta tener
  el dato: el umbral `MV_MIN_VALIDO` cumple su función de detectar sonda desconectada y no se
  baja a ciegas.
- Se mantiene la limitación de diseño ya documentada: los LED verde/rojo **simulan** el estado de
  la válvula; esta maqueta no gobierna una acometida de gas real.

## 3. Comportamiento de malla observado en el registro

- Los tres nodos y el border router forman la malla en **canal 25**, red `SCI-Combustion`,
  prefijo `fda6:33e6:935e:c4df::/64`. En el log del Nodo 1 se ven la tabla de rutas con el leader
  `0xa400` y el resto de routers, y el intercambio CoAP `GET /env/air` leader → nodo.
- Aparecen mensajes `Failed to process Link Accept: Security` y `Failed to process
  Advertisement: NoRoute` durante el *attach* inicial. Son transitorios del proceso de unión
  (routers aún sincronizando `keyseq`/rutas) y la malla converge después. **No** se observó que
  impidan la operación una vez formada la red. Si fueran persistentes en régimen, revisar.
- La purga de nodos fantasma (commit `2b0fe08`, `PURGA_SEG=45 s`) evita que un RLOC viejo quede
  como "caído" tras una reconexión y dispare FALLO/actuaciones falsas en el panel.

## 4. Estado de cierre

| Nodo | Conexión a malla | Sensor | Actuador | Mensajería emergencia | Nivel |
|---|---|---|---|---|---|
| Nodo 1 | Sí (tras erase-flash) | MQ-6 lee pero bajo/intermitente | Válvula no cierra en estímulo observado | Activa buzzer N3 y N2 vía central | OBS-P / incidencia abierta |
| Nodo 2 | Sí | MQ-7 sube limpio, BMP180 OK | Extractor local sin parpadeo (Opción A) | Dispara N3 por CO y por temperatura | OBS-P |
| Nodo 3 | Sí | MQ-7 | Baliza + buzzer ON/OFF | Recibe alarma local y remota | OBS-P |

**Pendientes inmediatos:** (1) medir gas máximo y alimentación del MQ-6 del Nodo 1; (2) registrar
valor de CO en la conmutación del extractor del Nodo 2 (PV-04B cruzado); (3) verificación cruzada
con firma de un integrante distinto; (4) tras cerrar el Nodo 1, fusionar
`integra/thread-mesh-central` → `main`.
