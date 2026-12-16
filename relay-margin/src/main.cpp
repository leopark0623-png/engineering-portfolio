#include "relay_margin.hpp"

#include <charconv>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string_view>

namespace {

double number(std::string_view text, const char* field) {
    double value{};
    const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() || !std::isfinite(value))
        throw std::invalid_argument(std::string("invalid ") + field + ": " + std::string(text));
    return value;
}

std::vector<std::string> split(const std::string& line) {
    std::vector<std::string> fields;
    std::stringstream stream(line);
    for (std::string field; std::getline(stream, field, ',');) fields.push_back(field);
    if (!line.empty() && line.back() == ',') fields.emplace_back();
    return fields;
}

std::vector<relay::Device> read_devices(const std::string& path) {
    std::ifstream input(path);
    if (!input) throw std::runtime_error("cannot open input: " + path);
    std::string line;
    if (!std::getline(input, line) || line != "name,downstream,curve,pickup_a,tms,tms_step,tms_max")
        throw std::invalid_argument("unexpected CSV header");
    std::vector<relay::Device> devices;
    while (std::getline(input, line)) {
        if (line.empty()) continue;
        const auto f = split(line);
        if (f.size() != 7) throw std::invalid_argument("expected seven CSV fields");
        relay::Device d{f[0], f[1], f[2], number(f[3], "pickup"), number(f[4], "TMS"),
                        number(f[5], "TMS step"), number(f[6], "TMS maximum")};
        if (d.name.empty() || !(d.pickup_a > 0) || !(d.tms > 0) || !(d.tms_step > 0) ||
            d.tms > d.tms_max) throw std::invalid_argument("invalid device settings: " + d.name);
        relay::curve_for(d.curve);
        for (const auto& old : devices)
            if (old.name == d.name) throw std::invalid_argument("duplicate device: " + d.name);
        devices.push_back(d);
    }
    if (devices.empty()) throw std::invalid_argument("no devices");
    return devices;
}

std::vector<double> log_sweep(double low, double high, int count) {
    if (!(low > 0) || !(high > low) || count < 2 || count > 100000)
        throw std::invalid_argument("invalid current sweep");
    std::vector<double> values;
    values.reserve(static_cast<std::size_t>(count));
    const double ratio = high / low;
    for (int i = 0; i < count; ++i)
        values.push_back(low * std::pow(ratio, static_cast<double>(i) / (count - 1)));
    return values;
}

}  // namespace

int main(int argc, char** argv) {
    try {
        if (argc != 6) {
            std::cerr << "usage: relay-margin devices.csv low_A high_A points margin_s\n";
            return 2;
        }
        auto devices = read_devices(argv[1]);
        const double requested_points = number(argv[4], "point count");
        if (requested_points != std::floor(requested_points) || requested_points < 2.0 ||
            requested_points > 100000.0)
            throw std::invalid_argument("point count must be an integer from 2 to 100000");
        const auto currents = log_sweep(number(argv[2], "low current"), number(argv[3], "high current"),
                                        static_cast<int>(requested_points));
        const double margin = number(argv[5], "margin");
        const auto result = relay::coordinate(devices, currents, margin);
        std::cout << std::setprecision(12)
                  << "upstream,downstream,baseline_tms,tuned_tms,baseline_min_margin_s,"
                     "baseline_at_a,tuned_min_margin_s,tuned_at_a\n";
        for (const auto& p : result.pairs)
            std::cout << p.upstream << ',' << p.downstream << ',' << p.baseline_tms << ','
                      << p.tuned_tms << ',' << p.baseline_margin_s << ',' << p.baseline_at_a << ','
                      << p.tuned_margin_s << ',' << p.tuned_at_a << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "relay-margin: " << error.what() << '\n';
        return 2;
    }
}
