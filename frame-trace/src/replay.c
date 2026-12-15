#include "frame.h"
#include <inttypes.h>
#include <stdio.h>

static void emit(uintmax_t offset, ft_event e)
{
    static const char *const names[] = {
        "none", "first", "ok", "gap", "duplicate", "uncertain", "bad_crc",
        "bad_version", "bad_escape", "short", "overflow", "truncated"
    };
    if (e.status == FT_NONE) return;
    printf("%" PRIuMAX ",%s,", offset, names[e.status]);
    switch (e.status) {
    case FT_FIRST:
    case FT_OK:
    case FT_GAP:
        printf("%u,%d,%u,%u\n", (unsigned)e.seq, (int)e.temp_centi_c,
               (unsigned)e.bus_mv, (unsigned)e.missing);
        break;
    case FT_DUPLICATE:
    case FT_UNCERTAIN:
        printf("%u,,,\n", (unsigned)e.seq);
        break;
    default:
        puts(",,,");
    }
}

int main(void)
{
    ft_decoder d = {0};
    uintmax_t count = 0;
    puts("bytes_consumed,status,seq,temp_centi_c,bus_mv,missing");
    int byte;
    while ((byte = getchar()) != EOF) {
        ++count;
        emit(count, ft_push(&d, (uint8_t)byte));
    }
    if (ferror(stdin)) {
        fputs("input read failed\n", stderr);
        return 2;
    }
    emit(count, ft_finish(&d));
    return (fflush(stdout) || ferror(stdout)) ? 2 : 0;
}
