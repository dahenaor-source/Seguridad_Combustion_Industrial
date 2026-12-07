# Diseño: coordinación entre nodos por la malla (P2P) sin central

## Motivación
El sistema tiene una central (BeaglePlay) que coordina la evacuación entre zonas:
si el Nodo 2 detecta CO, la central ordena la baliza del Nodo 3. Pero cuando la
central se apaga, esa coordinación entre zonas se pierde (cada nodo solo protege
lo suyo). Este diseño añade una **capa de coordinación directa entre nodos** por
la malla Thread, de modo que la evacuación entre zonas funcione **aunque la
central esté apagada**.

Requisito asociado: coordinación distribuida sobre la malla (materia IoT) además
de la autonomía local de RF-07.

## Modelo: anuncio, no mando
Cada nodo, cuando entra en **emergencia local**, **emite** un anuncio por la
malla: *"tengo una emergencia en mi zona"*. No ordena nada a nadie. Cada nodo que
lo recibe **decide por sí mismo** qué hacer con esa información.

Esto evita el problema de "¿quién manda?" cuando la central vuelve: los nodos no
se dan órdenes entre ellos, solo se informan. La autoridad de mando sigue siendo
de la central; la malla solo propaga información de estado.

## Transporte
- **CoAP sobre OpenThread**, puerto 5683 (el mismo que la telemetría), carga
  **CBOR**. Coherente con el resto del sistema.
- Recurso nuevo: `PUT /alerta` con payload CBOR `{"z": zona, "t": tipo, "n": nodo}`.
  - `t` (tipo): 1 = gas, 2 = CO, 3 = sobretemperatura.
- Destino: **multicast realm-local `ff03::1`** (all-nodes de la malla). Se elige
  multicast en lugar de unicast a RLOCs porque los RLOC cambian al reiniciar un
  nodo; el grupo multicast es estable y no requiere configuración ni
  descubrimiento previo. Cada nodo se suscribe al grupo al arrancar
  (`otIp6SubscribeMulticastAddress`).
- Mensaje **NON confirmable** (sin ACK): con varios receptores un ACK no tiene
  sentido. La fiabilidad se obtiene por **reemisión periódica** mientras dure la
  emergencia (cada ~2 s), no por reintento con acuse.

## OR de seguridad de tres fuentes
La salida de cada actuador se decide por OR de fuentes independientes:

```
salida = demanda_local  ||  orden_central(remota)  ||  alerta_malla(P2P)
```

- `local`: el propio sensor del nodo supera su umbral (o falla de sonda).
- `remota`: la central ordenó el actuador (PUT /act/...). **Sigue teniendo
  prioridad de presencia**: cuando la central está viva, su orden es una de las
  fuentes del OR, igual que antes. La malla **no la reemplaza**, es una fuente
  **adicional**.
- `malla`: otro nodo anunció una emergencia (recibida hace poco). Permite la
  coordinación entre zonas sin central.

La capa de malla **solo enciende, nunca apaga por sí sola**: un anuncio activa la
fuente `malla`; su cese se gestiona por **frescura** (TTL ~8 s). Si dejan de
llegar anuncios, la fuente expira sola. Así ningún nodo queda trabado esperando
un "ya pasó" que podría perderse.

## Roles por nodo (implementación actual)
| Nodo | Emite alerta cuando… | Reacciona a alerta ajena |
|---|---|---|
| Nodo 2 (horno / CO + temp) | hay demanda local de extracción (CO ≥ 18 %, temp ≥ 60 °C, o falla de sonda) | — (ya protege su zona con el extractor) |
| Nodo 3 (pasillo / baliza) | — | **Sí**: enciende la baliza ante cualquier emergencia de otra zona |
| Nodo 1 (gas / válvula) | hay gas en umbral de corte (≥ 35 %) o falla de sonda | **No** (por diseño): la válvula es demasiado crítica para cerrarla por un evento de otra zona; solo la cierra su propio gas/falla |

El caso objetivo **Nodo 2 (CO) → Nodo 3 (baliza), sin central** queda cubierto:
el Nodo 2 emite y el Nodo 3 enciende la baliza por la fuente `malla`. Además el
**Nodo 1 anuncia gas**, de modo que el pasillo (Nodo 3) también evacúa ante una
fuga de gas sin central.

### Por qué el Nodo 1 emite pero no reacciona
La válvula de gas es un actuador de corte de combustible: cerrarla ante un evento
de **otra** zona (p. ej. CO en el horno) podría dejar sin suministro una zona que
no lo requiere, e introducir un riesgo operativo. Por eso el Nodo 1 **solo
informa** su propia emergencia a la malla; su válvula únicamente la cierra su
lógica local (gas/falla) o una orden explícita de la central. Es una asimetría
deliberada: evacuar (baliza) es seguro de propagar; cortar gas no lo es.

## Prueba de aceptación (sin central)
1. Apagar la BeaglePlay (`poweroff`). Verificar que ya no coordina.
2. Confirmar los 3 nodos en la malla (OpenThread eligió líder entre ellos).
3. Inyectar CO al Nodo 2 hasta superar su umbral → extractor del Nodo 2 ON.
4. **Esperado**: el Nodo 3 enciende su baliza (buzzer + LED) sin central,
   mostrando en su log `BALIZA ACTIVADA (remota=0 local=0 malla=1)` y
   `Alerta de malla recibida: zona=2 tipo=2 origen=nodo2`.
5. Ventilar el Nodo 2 hasta que cese su demanda → deja de emitir → la fuente
   `malla` del Nodo 3 expira por frescura (~8 s) y la baliza se apaga.

## Convivencia con la central
Cuando la central está encendida, ambos caminos coexisten sin conflicto: la
central ordena por unicast (`/act/alarm`) y los nodos además se anuncian por
multicast (`/alerta`). El OR combina ambas fuentes; no se contradicen porque la
malla solo añade activaciones, nunca cancela una orden de la central.

## Archivos
- `firmware/common/mesh_alerta.h` / `mesh_alerta.c`: módulo compartido (emisor +
  receptor + frescura). Lo compilan el Nodo 2 y el Nodo 3 vía sus `main/CMakeLists.txt`.
- Integración: `mesh_alerta_init(<id>)` en `coap_init_recursos()` de cada nodo;
  emisión en la tarea de muestreo del Nodo 2; `mesh_alerta_activa()` como tercera
  fuente del OR en el Nodo 3.
