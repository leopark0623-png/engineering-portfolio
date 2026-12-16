#ifndef ISR_RING_H
#define ISR_RING_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdatomic.h>

#define ISR_RING_CAPACITY 8u

typedef struct {
    _Atomic size_t head;
    _Atomic size_t tail;
    _Atomic unsigned drops;
    uint32_t slots[ISR_RING_CAPACITY];
} isr_ring_t;

void isr_ring_init(isr_ring_t *ring);
bool isr_ring_push(isr_ring_t *ring, uint32_t value);
bool isr_ring_pop(isr_ring_t *ring, uint32_t *value);
size_t isr_ring_depth(const isr_ring_t *ring);
unsigned isr_ring_drops(const isr_ring_t *ring);

#endif
