#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <vector>

int parse(const char* text, const char* name) {
    char* end = nullptr;
    const long value = std::strtol(text, &end, 10);
    if (*text == '\0' || *end != '\0' || value < 0 || value > 1000000)
        throw std::invalid_argument(name);
    return static_cast<int>(value);
}

int main(int argc, char** argv) {
    if (argc != 4) {
        std::cerr << "usage: cdc_model EVENT_COUNT GAP_CYCLES START_PHASE_NS\n";
        return 2;
    }
    try {
        const int count = parse(argv[1], "event_count");
        const int gap = parse(argv[2], "gap_cycles");
        const int phase = parse(argv[3], "start_phase_ns");
        if (count == 0) throw std::invalid_argument("event_count");

        constexpr int src_period = 6;
        constexpr int dst_period = 20;
        constexpr int dst_phase = 3;
        const int separation = (gap + 2) * src_period;
        std::vector<int> events;
        events.reserve(count);
        for (int i = 0; i < count; ++i)
            events.push_back(phase + src_period + i * separation);

        int toggle = 0, meta = 0, value = 0, delayed = 0;
        int received = 0;
        std::size_t event_index = 0;
        const int end_time = events.back() + 6 * dst_period;
        for (int edge = dst_phase; edge <= end_time; edge += dst_period) {
            while (event_index < events.size() && events[event_index] <= edge) {
                toggle ^= 1;
                ++event_index;
            }
            const int old_meta = meta;
            const int old_value = value;
            const int old_delayed = delayed;
            meta = toggle;
            value = old_meta;
            delayed = old_value;
            received += old_value ^ old_delayed;
        }
        std::cout << count << ',' << received << ',' << count - received
                  << ',' << separation << '\n';
    } catch (const std::exception& error) {
        std::cerr << "invalid " << error.what() << '\n';
        return 2;
    }
}
