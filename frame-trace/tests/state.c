#include "../src/frame.h"
#include <assert.h>
#include <stddef.h>

/* Two independent input streams can be interleaved down to the byte. */
int main(void)
{
    static const uint8_t packet[] = {0x7e, 0x01, 0x00, 0x2e, 0x09, 0xe4, 0x0c, 0xcf, 0x5d, 0x7e};
    ft_decoder a = {0}, b = {0};
    for (size_t i = 0; i < sizeof packet; ++i) {
        ft_event e = ft_push(&a, packet[i]);
        if (i + 1 == sizeof packet) {
            assert(e.status == FT_FIRST && e.temp_centi_c == 2350 && e.bus_mv == 3300);
        } else {
            assert(e.status == FT_NONE);
        }
        ft_push(&b, i == 0 ? 0x7e : 0x45);
    }
    assert(ft_finish(&b).status == FT_OVERFLOW);
    assert(ft_finish(&b).status == FT_NONE);
    assert(ft_finish(&a).status == FT_NONE);
    for (size_t i = 0; i < sizeof packet; ++i) {
        ft_event e = ft_push(&a, packet[i]);
        assert(e.status == (i + 1 == sizeof packet ? FT_FIRST : FT_NONE));
    }
    assert(ft_finish(&a).status == FT_NONE);
    return 0;
}
