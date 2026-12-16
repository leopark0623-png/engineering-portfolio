#include "isr_ring.h"
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>

#define TRANSFERS 200000u

static isr_ring_t ring;
static _Atomic unsigned errors;

static void *producer(void *unused) {
    (void)unused;
    for (uint32_t value = 0; value < TRANSFERS; ++value) {
        while (!isr_ring_push(&ring, value))
            sched_yield();
    }
    return NULL;
}

static void *consumer(void *unused) {
    (void)unused;
    for (uint32_t expected = 0; expected < TRANSFERS; ++expected) {
        uint32_t value;
        while (!isr_ring_pop(&ring, &value))
            sched_yield();
        if (value != expected)
            atomic_fetch_add_explicit(&errors, 1u, memory_order_relaxed);
    }
    return NULL;
}

int main(void) {
    pthread_t producer_thread, consumer_thread;
    isr_ring_init(&ring);
    atomic_init(&errors, 0u);
    if (pthread_create(&producer_thread, NULL, producer, NULL) != 0)
        return 2;
    if (pthread_create(&consumer_thread, NULL, consumer, NULL) != 0)
        return 2;
    if (pthread_join(producer_thread, NULL) != 0)
        return 2;
    if (pthread_join(consumer_thread, NULL) != 0)
        return 2;
    printf("transfers=%u errors=%u final_depth=%zu drops=%u\n", TRANSFERS,
           atomic_load_explicit(&errors, memory_order_relaxed),
           isr_ring_depth(&ring), isr_ring_drops(&ring));
    return atomic_load_explicit(&errors, memory_order_relaxed) == 0u ? 0 : 1;
}
