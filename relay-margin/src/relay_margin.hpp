#ifndef RELAY_MARGIN_HPP
#define RELAY_MARGIN_HPP

#include <cmath>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace relay {

struct Curve {
    double k;
    double alpha;
};

inline Curve curve_for(const std::string& name) {
    if (name == "standard_inverse") return {0.14, 0.02};
    if (name == "very_inverse") return {13.5, 1.0};
    if (name == "extremely_inverse") return {80.0, 2.0};
    throw std::invalid_argument("unknown curve: " + name);
}

struct Device {
    std::string name;
    std::string downstream;
    std::string curve;
    double pickup_a{};
    double tms{};
    double tms_step{};
    double tms_max{};
};

inline double base_time(const Device& d, double current_a) {
    if (!(current_a > d.pickup_a)) return std::numeric_limits<double>::infinity();
    const Curve c = curve_for(d.curve);
    const double multiple = current_a / d.pickup_a;
    const double denominator = std::pow(multiple, c.alpha) - 1.0;
    if (!(denominator > 0.0) || !std::isfinite(denominator))
        throw std::runtime_error("invalid trip-time denominator");
    return c.k / denominator;
}

inline double trip_time(const Device& d, double current_a) {
    return d.tms * base_time(d, current_a);
}

inline double quantize_up(double value, double step) {
    const double scaled = value / step;
    return std::ceil(scaled - 1e-12) * step;
}

struct PairResult {
    std::string upstream;
    std::string downstream;
    double baseline_tms{};
    double tuned_tms{};
    double baseline_margin_s{std::numeric_limits<double>::infinity()};
    double tuned_margin_s{std::numeric_limits<double>::infinity()};
    double baseline_at_a{};
    double tuned_at_a{};
};

struct Analysis {
    std::vector<Device> tuned;
    std::vector<PairResult> pairs;
};

inline Analysis coordinate(const std::vector<Device>& input,
                           const std::vector<double>& currents,
                           double required_margin_s) {
    if (!(required_margin_s >= 0.0) || !std::isfinite(required_margin_s))
        throw std::invalid_argument("margin must be finite and nonnegative");
    Analysis out{input, {}};
    for (std::size_t i = 0; i < out.tuned.size(); ++i) {
        Device& up = out.tuned[i];
        if (up.downstream.empty()) continue;
        std::size_t downstream_index = out.tuned.size();
        for (std::size_t j = 0; j < out.tuned.size(); ++j)
            if (out.tuned[j].name == up.downstream) downstream_index = j;
        if (downstream_index == out.tuned.size())
            throw std::invalid_argument("unknown downstream device for " + up.name + ": " + up.downstream);
        if (downstream_index >= i)
            throw std::invalid_argument("devices must list downstream relays before upstream relays");
        const Device& down = out.tuned[downstream_index];
        PairResult pair{up.name, down.name, up.tms, up.tms};
        double required_tms = up.tms;
        bool compared = false;
        for (double current : currents) {
            const double down_time = trip_time(down, current);
            const double up_base = base_time(up, current);
            if (!std::isfinite(down_time) || !std::isfinite(up_base)) continue;
            compared = true;
            const double baseline = up.tms * up_base - down_time;
            if (baseline < pair.baseline_margin_s) {
                pair.baseline_margin_s = baseline;
                pair.baseline_at_a = current;
            }
            required_tms = std::max(required_tms, (down_time + required_margin_s) / up_base);
        }
        if (!compared) throw std::invalid_argument("no current makes both devices trip: " + up.name);
        up.tms = quantize_up(required_tms, up.tms_step);
        if (up.tms > up.tms_max + 1e-12)
            throw std::runtime_error("coordination requires TMS above maximum for " + up.name);
        pair.tuned_tms = up.tms;
        for (double current : currents) {
            const double down_time = trip_time(down, current);
            const double up_time = trip_time(up, current);
            if (!std::isfinite(down_time) || !std::isfinite(up_time)) continue;
            const double margin = up_time - down_time;
            if (margin < pair.tuned_margin_s) {
                pair.tuned_margin_s = margin;
                pair.tuned_at_a = current;
            }
        }
        out.pairs.push_back(pair);
    }
    return out;
}

}  // namespace relay

#endif

