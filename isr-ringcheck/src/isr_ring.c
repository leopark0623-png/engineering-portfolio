#include "isr_ring.h"

void isr_ring_init(isr_ring_t *ring) {
    atomic_init(&ring->head, 0u);
    atomic_init(&ring->tail, 0u);
    atomic_init(&ring->drops, 0u);
}

bool isr_ring_push(isr_ring_t *ring, uint32_t value) {
    const size_t head = atomic_load_explicit(&ring->head, memory_order_relaxed);
    const size_t tail = atomic_load_explicit(&ring->tail, memory_order_acquire);
    if (head - tail >= ISR_RING_CAPACITY) {
        atomic_fetch_add_explicit(&ring->drops, 1u, memory_order_relaxed);
        return false;
    }
    ring->slots[head % ISR_RING_CAPACITY] = value;
    atomic_store_explicit(&ring->head, head + 1u, memory_order_release);
    return true;
}

bool isr_ring_pop(isr_ring_t *ring, uint32_t *value) {
    const size_t tail = atomic_load_explicit(&ring->tail, memory_order_relaxed);
    const size_t head = atomic_load_explicit(&ring->head, memory_order_acquire);
    if (tail == head)
        return false;
    *value = ring->slots[tail % ISR_RING_CAPACITY];
    atomic_store_explicit(&ring->tail, tail + 1u, memory_order_release);
    return true;
}

size_t isr_ring_depth(const isr_ring_t *ring) {
    const size_t head = atomic_load_explicit(&ring->head, memory_order_acquire);
    const size_t tail = atomic_load_explicit(&ring->tail, memory_order_acquire);
    return head - tail;
}

unsigned isr_ring_drops(const isr_ring_t *ring) {
    return atomic_load_explicit(&ring->drops, memory_order_relaxed);
}
