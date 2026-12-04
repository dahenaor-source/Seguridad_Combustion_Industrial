#include <assert.h>
#include <stdio.h>

#include "../firmware/nodo2_horno/main/extractor_control.h"

static bool sample(bool previous, bool fault, float co, bool temp_valid, float temp)
{
    return sci_extractor_local_demand(previous, fault, co, temp_valid, temp,
                                      18.0f, 12.0f, 60.0f);
}

int main(void)
{
    bool local = sample(false, false, 1.0f, true, 24.0f);
    assert(!local);

    /* Caso reportado: umbral web=6, lectura N2=7 (bajo OFF local=12).
     * Muchos ciclos locales no pueden cancelar una orden remota vigente.
     * La misma regla sirve si la central solicita por riesgo en otro nodo. */
    bool remote = true;
    for (int i = 0; i < 30; ++i) {
        local = sample(local, false, 7.0f, true, 24.0f);
        assert(sci_extractor_output(local, remote));
    }
    remote = false;
    assert(!sci_extractor_output(local, remote));

    /* OFF remoto libera la peticion; no anula la proteccion local ni su histeresis. */
    local = sample(local, false, 18.0f, true, 24.0f);
    assert(sci_extractor_output(local, false));
    local = sample(local, false, 15.0f, true, 24.0f);
    assert(sci_extractor_output(local, false));
    local = sample(local, false, 12.0f, true, 24.0f);
    assert(!sci_extractor_output(local, false));
    assert(!sample(false, false, 15.0f, true, 24.0f));

    /* Un fallo de sonda o temperatura alta mantiene la salida pese al OFF remoto. */
    local = sample(false, true, 1.0f, true, 24.0f);
    assert(sci_extractor_output(local, false));
    local = sample(local, false, 1.0f, true, 60.0f);
    assert(sci_extractor_output(local, false));
    local = sample(local, false, 1.0f, true, 59.0f);
    assert(!sci_extractor_output(local, false));

    puts("PASS: demanda remota persistente, liberacion, histeresis y proteccion local");
    return 0;
}
