#ifndef FRAME_TRACE_H
#define FRAME_TRACE_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    FT_NONE, FT_FIRST, FT_OK, FT_GAP, FT_DUPLICATE, FT_UNCERTAIN,
    FT_BAD_CRC, FT_BAD_VERSION, FT_BAD_ESCAPE, FT_SHORT, FT_OVERFLOW, FT_TRUNCATED
} ft_status;

typedef struct {
    ft_status status;
    uint8_t seq, missing;
    int16_t temp_centi_c;
    uint16_t bus_mv;
} ft_event;

/* Zero-initialize once per stream. The members below belong to the decoder. */
typedef struct {
    uint8_t body[8];
    uint8_t used, last;
    bool in_frame, escaped, have_last;
    uint8_t fault;
} ft_decoder;

/* Pass a live decoder. Retain it across reads, including short reads.
   Only FIRST, OK and GAP carry a usable measurement. */
ft_event ft_push(ft_decoder *d, uint8_t byte);
/* End the capture, report an unfinished frame and reset all stream state. */
ft_event ft_finish(ft_decoder *d);

#endif
