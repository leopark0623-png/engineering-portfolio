// Measure the complex response of the production audio path using an impulse.
#include "../src/bass_eq.hpp"
#include <algorithm>
#include <cmath>
#include <complex>
#include <iomanip>
#include <iostream>
#include <vector>
#include <set>

int main() {
    const double tau = 2 * std::acos(-1.0);
    std::cout << "sample_rate_hz,frequency_hz,gain_db,phase_deg\n" << std::setprecision(13);
    for (const int rate : {16000, 24000, 44100, 48000, 96000, 192000}) {
        bass::Equalizer eq(rate, 1, {5, -5, 3});
        std::vector<double> impulse(rate / 2);
        impulse.front() = 1.0;
        for (std::size_t pos = 0; pos < impulse.size(); pos += 127) {
            if (!eq.process(impulse.data()+pos, std::min<std::size_t>(127, impulse.size()-pos)))
                return 1;
        }
        for (int f : std::set<int>{0, 20, 31, 41, 55, 65, 80, 100, 125, 160, 200, 250, 315, 400,
                      450, 500, 630, 800, 1000, 1250, 1600, 2000, 2400, 3150, 4000,
                      5000, 6300, 8000, 10000, 12000, 16000, 20000, rate/2}) {
            if (f > rate/2) continue;
            const auto step = std::polar(1.0, -tau*f/rate);
            std::complex<double> phase{1,0}, response{0,0};
            for (double y : impulse) {
                response += y*phase;
                phase *= step;
            }
            std::cout << rate << ',' << f << ',' << 20*std::log10(std::abs(response))
                      << ',' << std::arg(response)*360/tau << '\n';
        }
    }
}
