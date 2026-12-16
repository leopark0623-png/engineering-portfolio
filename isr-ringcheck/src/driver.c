#include "isr_ring.h"
#include <inttypes.h>
#include <stdio.h>

int main(void) {
    isr_ring_t ring;
    isr_ring_init(&ring);
    char command;
    while (scanf(" %c", &command) == 1) {
        if (command == 'R') {
            isr_ring_init(&ring);
        } else if (command == 'P') {
            uint32_t value;
            if (scanf(" %" SCNu32, &value) != 1)
                return 2;
            const bool accepted = isr_ring_push(&ring, value);
            printf("P,%" PRIu32 ",%u,%zu,%u\n", value, accepted,
                   isr_ring_depth(&ring), isr_ring_drops(&ring));
        } else if (command == 'C') {
            uint32_t value = 0u;
            const bool accepted = isr_ring_pop(&ring, &value);
            printf("C,%" PRIu32 ",%u,%zu,%u\n", value, accepted,
                   isr_ring_depth(&ring), isr_ring_drops(&ring));
        } else {
            return 2;
        }
    }
    return 0;
}
