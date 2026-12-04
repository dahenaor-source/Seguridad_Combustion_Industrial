#ifndef SCI_EXTRACTOR_CONTROL_H
#define SCI_EXTRACTOR_CONTROL_H

#include <stdbool.h>

/* La demanda local conserva su propia histeresis. Una orden remota no debe
 * convertirse en demanda local ni perderse cuando el sensor local esta bajo. */
static inline bool sci_extractor_local_demand(bool previous, bool sensor_fault,
                                             float co, bool temperature_valid,
                                             float temperature, float co_on,
                                             float co_off, float temperature_on)
{
    if (sensor_fault || co >= co_on ||
        (temperature_valid && temperature >= temperature_on)) {
        return true;
    }
    if (co <= co_off &&
        (!temperature_valid || temperature < temperature_on)) {
        return false;
    }
    return previous;
}

static inline bool sci_extractor_output(bool local, bool remote)
{
    return local || remote;
}

#endif
