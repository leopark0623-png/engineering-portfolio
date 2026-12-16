#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

struct Sample { long long t; int high; int low; int estop; };

static std::vector<Sample> load(const std::string& path) {
    std::ifstream input(path);
    if (!input) throw std::runtime_error("cannot open input");
    std::string line;
    std::getline(input, line);
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line != "time_ns,high_gate,low_gate,estop") throw std::runtime_error("bad header");
    std::vector<Sample> rows;
    while (std::getline(input, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        std::replace(line.begin(), line.end(), ',', ' ');
        std::istringstream parser(line);
        Sample sample{};
        if (!(parser >> sample.t >> sample.high >> sample.low >> sample.estop))
            throw std::runtime_error("bad row");
        rows.push_back(sample);
    }
    return rows;
}

int main(int argc, char** argv) {
    if (argc != 5) {
        std::cerr << "usage: reference CSV DEADTIME MIN_PULSE ESTOP_LIMIT\n";
        return 2;
    }
    try {
        const auto rows = load(argv[1]);
        const long long deadtime_limit = std::stoll(argv[2]);
        const long long pulse_limit = std::stoll(argv[3]);
        const long long estop_limit = std::stoll(argv[4]);
        if (rows.size() < 2 || rows.front().high || rows.front().low)
            throw std::runtime_error("invalid initial log state");
        for (std::size_t i = 0; i < rows.size(); ++i) {
            if ((rows[i].high & ~1) || (rows[i].low & ~1) || (rows[i].estop & ~1))
                throw std::runtime_error("nonbinary input");
            if (i && rows[i].t <= rows[i - 1].t) throw std::runtime_error("nonmonotonic time");
        }

        const long long none = std::numeric_limits<long long>::max();
        long long high_on = none, low_on = none;
        long long high_off = rows.front().t, low_off = rows.front().t;
        long long min_deadtime = none, min_pulse = none;
        long long estop_time = none, shutdown_time = none;
        std::set<std::string> errors;

        for (std::size_t i = 0; i < rows.size(); ++i) {
            const auto& current = rows[i];
            const auto& previous = rows[i ? i - 1 : 0];
            if (current.high && current.low) errors.insert("OVERLAP");
            if (i) {
                if (previous.high && !current.high) {
                    high_off = current.t;
                    if (high_on != none) {
                        const auto width = current.t - high_on;
                        min_pulse = std::min(min_pulse, width);
                        if (width < pulse_limit) errors.insert("PULSE_HIGH");
                    }
                    high_on = none;
                }
                if (previous.low && !current.low) {
                    low_off = current.t;
                    if (low_on != none) {
                        const auto width = current.t - low_on;
                        min_pulse = std::min(min_pulse, width);
                        if (width < pulse_limit) errors.insert("PULSE_LOW");
                    }
                    low_on = none;
                }
                if (!previous.high && current.high) {
                    const auto gap = current.t - low_off;
                    min_deadtime = std::min(min_deadtime, gap);
                    if (gap < deadtime_limit) errors.insert("DEADTIME_HIGH");
                    high_on = current.t;
                }
                if (!previous.low && current.low) {
                    const auto gap = current.t - high_off;
                    min_deadtime = std::min(min_deadtime, gap);
                    if (gap < deadtime_limit) errors.insert("DEADTIME_LOW");
                    low_on = current.t;
                }
            }
            if (estop_time == none && current.estop) estop_time = current.t;
            if (estop_time != none && shutdown_time == none && !current.high && !current.low)
                shutdown_time = current.t;
        }
        if (high_on != none) errors.insert("UNTERMINATED_HIGH");
        if (low_on != none) errors.insert("UNTERMINATED_LOW");
        long long latency = none;
        if (estop_time != none) {
            if (shutdown_time == none) errors.insert("ESTOP_RESPONSE");
            else {
                latency = shutdown_time - estop_time;
                if (latency > estop_limit) errors.insert("ESTOP_RESPONSE");
            }
        }

        std::cout << "safe=" << (errors.empty() ? 1 : 0) << '\n';
        std::cout << "min_deadtime_ns=" << (min_deadtime == none ? "na" : std::to_string(min_deadtime)) << '\n';
        std::cout << "min_pulse_ns=" << (min_pulse == none ? "na" : std::to_string(min_pulse)) << '\n';
        std::cout << "estop_latency_ns=" << (latency == none ? "na" : std::to_string(latency)) << '\n';
        std::cout << "violations=";
        bool first = true;
        for (const auto& error : errors) {
            if (!first) std::cout << ';';
            std::cout << error;
            first = false;
        }
        std::cout << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
    return 0;
}

