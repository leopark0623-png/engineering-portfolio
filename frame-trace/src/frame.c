#include "frame.h"

enum { FLAG = 0x7e, ESC = 0x7d, MASK = 0x20 };

static uint16_t crc16(const uint8_t *data, unsigned size)
{
    uint16_t crc = 0xffffu;
    for (unsigned i = 0; i < size; ++i) {
        crc ^= (uint16_t)((unsigned)data[i] << 8);
        for (unsigned bit = 0; bit < 8; ++bit) {
            unsigned poly = (crc & 0x8000u) ? 0x1021u : 0u;
            crc = (uint16_t)(((unsigned)crc << 1) ^ poly);
        }
    }
    return crc;
}

static uint16_t read_le(const uint8_t *p)
{
    return (uint16_t)((unsigned)p[0] | ((unsigned)p[1] << 8));
}

static ft_event classify(ft_decoder *d)
{
    if (d->fault) return (ft_event){.status = (ft_status)d->fault};
    if (d->escaped) return (ft_event){.status = FT_BAD_ESCAPE};
    if (!d->used) return (ft_event){0};
    if (d->used != sizeof d->body) return (ft_event){.status = FT_SHORT};

    const uint8_t *b = d->body;
    if (crc16(b, 6) != read_le(b + 6)) return (ft_event){.status = FT_BAD_CRC};
    if (b[0] != 1) return (ft_event){.status = FT_BAD_VERSION};

    ft_event e = {.status = FT_FIRST, .seq = b[1]};
    if (d->have_last) {
        /* Modulo 256. Never advance the anchor on a repeat or ambiguous jump. */
        uint8_t delta = (uint8_t)(e.seq - d->last);
        if (delta == 0 || delta >= 128) {
            e.status = delta == 0 ? FT_DUPLICATE : FT_UNCERTAIN;
            return e;
        }
        e.status = delta == 1 ? FT_OK : FT_GAP;
        e.missing = (uint8_t)(delta - 1u);
    }
    uint16_t word = read_le(b + 2);
    /* Avoid an out-of-range unsigned-to-signed conversion. */
    e.temp_centi_c = (int16_t)(word < 32768u ? (long)word : (long)word - 65536L);
    e.bus_mv = read_le(b + 4);
    d->have_last = true;
    d->last = e.seq;
    return e;
}

ft_event ft_push(ft_decoder *d, uint8_t byte)
{
    if (byte == FLAG) {
        ft_event e = d->in_frame ? classify(d) : (ft_event){0};
        d->in_frame = true;
        d->escaped = false;
        d->used = 0;
        d->fault = 0;
        return e;
    }
    if (!d->in_frame || d->fault) return (ft_event){0};

    if (d->escaped) {
        d->escaped = false;
        byte ^= MASK;
        if (byte != FLAG && byte != ESC) {
            d->fault = FT_BAD_ESCAPE;
            return (ft_event){0};
        }
    } else if (byte == ESC) {
        d->escaped = true;
        return (ft_event){0};
    }
    if (d->used == sizeof d->body) d->fault = FT_OVERFLOW;
    else d->body[d->used++] = byte;
    return (ft_event){0};
}

ft_event ft_finish(ft_decoder *d)
{
    ft_event e = {0};
    if (d->fault) e.status = (ft_status)d->fault;
    else if (d->used || d->escaped) e.status = FT_TRUNCATED;
    *d = (ft_decoder){0};
    return e;
}
