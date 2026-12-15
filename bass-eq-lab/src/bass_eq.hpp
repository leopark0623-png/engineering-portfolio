#ifndef BASS_EQ_LAB_BASS_EQ_HPP
#define BASS_EQ_LAB_BASS_EQ_HPP

#include <array>
#include <cmath>
#include <cstddef>
#include <stdexcept>

namespace bass {
using Gains = std::array<double, 3>;

class Equalizer {
    struct Coefficients {
        double b0, b1, b2, a1, a2;
    };

    struct State {
        double z1 = 0, z2 = 0;
        double tick(double x, const Coefficients& c) noexcept {
            // Transposed direct form II. Each channel owns its own delay pair.
            const double y = c.b0 * x + z1;
            z1 = c.b1 * x - c.a1 * y + z2;
            z2 = c.b2 * x - c.a2 * y;
            return y;
        }
    };

    static Coefficients bell(int rate, double hz, double q, double gain_db) {
        if (!std::isfinite(gain_db) || std::abs(gain_db) > 12.0)
            throw std::invalid_argument("gain must be in [-12, 12] dB");
        if (gain_db == 0) return {1, 0, 0, 0, 0};
        const double w = 2 * std::acos(-1.0) * hz / rate;
        const double a = std::pow(10.0, gain_db / 40.0);
        const double alpha = std::sin(w) / (2 * q);
        const double scale = 1 / (1 + alpha / a);
        const double first = -2 * std::cos(w) * scale;
        return {(1 + alpha * a) * scale, first, (1 - alpha * a) * scale,
                first, (1 - alpha / a) * scale};
    }

    std::array<Coefficients, 3> filters_{};
    std::array<std::array<State, 3>, 2> memory_{};
    std::size_t channels_;
    int ramp_frames_;
    int wet_frames_;
    bool bypass_ = false;

public:
    Equalizer(int rate, std::size_t channels, Gains db)
        : channels_(channels), ramp_frames_(rate / 200), wet_frames_(ramp_frames_) {
        if (rate < 16000 || rate > 192000 || (channels != 1 && channels != 2))
            throw std::invalid_argument("expected 16–192 kHz mono or stereo");
        filters_ = {bell(rate, 80, 0.80, db[0]), bell(rate, 450, 1.15, db[1]),
                    bell(rate, 2400, 0.90, db[2])};
    }

    // Call on the audio thread between blocks. Reversing a ramp preserves its position.
    void set_bypass(bool value) noexcept { bypass_ = value; }

    void reset() noexcept {
        memory_ = {};
        wet_frames_ = bypass_ ? 0 : ramp_frames_;
    }

    // count is the number of interleaved scalar samples. Accept full frames only.
    // A rejected block leaves the entire buffer and filter state unchanged.
    bool process(double* samples, std::size_t count) noexcept {
        if ((!samples && count) || count % channels_) return false;
        for (std::size_t i = 0; i < count; ++i)
            if (!std::isfinite(samples[i]) || std::abs(samples[i]) > 1) return false;

        for (std::size_t i = 0; i < count; i += channels_) {
            if (bypass_ && wet_frames_ > 0) --wet_frames_;
            if (!bypass_ && wet_frames_ < ramp_frames_) ++wet_frames_;
            const double wet = static_cast<double>(wet_frames_) / ramp_frames_;
            for (std::size_t ch = 0; ch < channels_; ++ch) {
                const double dry = samples[i + ch];
                double y = dry;
                // Keep the filter warm throughout bypass, including fully dry blocks.
                for (std::size_t band = 0; band < filters_.size(); ++band)
                    y = memory_[ch][band].tick(y, filters_[band]);
                samples[i + ch] = wet * y + (1 - wet) * dry;
            }
        }
        return true;
    }
};
} // namespace bass
#endif
