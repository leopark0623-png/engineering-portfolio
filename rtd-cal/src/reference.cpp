#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

constexpr double R0 = 100.0;
constexpr double A = 3.9083e-3;
constexpr double B = -5.775e-7;
constexpr double C = -4.183e-12;
constexpr int ADC_MAX = 65535;
constexpr double NOMINAL_CURRENT = 0.75e-3;
constexpr double NOMINAL_GAIN = 8.0;
constexpr double NOMINAL_VREF = 2.5;

static double resistance(double temperature) {
    if (temperature >= 0.0) return R0 * (1.0 + A * temperature + B * temperature * temperature);
    return R0 * (1.0 + A * temperature + B * temperature * temperature
                 + C * (temperature - 100.0) * temperature * temperature * temperature);
}

static double temperature(double rtd) {
    if (rtd < resistance(-200.0) || rtd > resistance(850.0)) throw std::runtime_error("range");
    double low = -200.0, high = 850.0;
    for (int iteration = 0; iteration < 80; ++iteration) {
        const double midpoint = (low + high) / 2.0;
        if (resistance(midpoint) < rtd) low = midpoint; else high = midpoint;
    }
    return (low + high) / 2.0;
}

static std::pair<int, bool> quantize(double voltage, double vref, double offset) {
    const auto rounded = static_cast<long long>(std::floor(voltage / vref * ADC_MAX + offset + 0.5));
    return {static_cast<int>(std::clamp<long long>(rounded, 0, ADC_MAX)), rounded < 0 || rounded > ADC_MAX};
}

int main(int argc, char** argv) {
    if (argc != 2) { std::cerr << "usage: reference vectors.csv\n"; return 2; }
    std::ifstream input(argv[1]);
    if (!input) { std::cerr << "cannot open vectors\n"; return 2; }
    std::string line;
    std::getline(input, line);
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line != "id,temperature_c,lead_high_ohm,lead_sense_ohm,lead_return_ohm,current_a,gain,vref_v,offset_total_lsb,offset_lead_lsb") {
        std::cerr << "bad header\n"; return 2;
    }
    std::cout << "id,total_code,lead_code,resistance_ohm,temperature_c,uncompensated_temperature_c,status\n";
    std::cout << std::setprecision(17);
    while (std::getline(input, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        for (char& character : line) if (character == ',') character = ' ';
        std::istringstream parser(line);
        std::string id;
        double truth, lead_high, lead_sense, lead_return, current, gain, vref, offset_total, offset_lead;
        if (!(parser >> id >> truth >> lead_high >> lead_sense >> lead_return >> current >> gain >> vref >> offset_total >> offset_lead)) {
            std::cerr << "bad row\n"; return 2;
        }
        const double rtd = resistance(truth);
        const auto total = quantize(current * gain * (rtd + lead_high + lead_return), vref, offset_total);
        const auto lead = quantize(current * gain * (lead_sense + lead_return), vref, offset_lead);
        if (total.second || lead.second) {
            std::cout << id << ',' << total.first << ',' << lead.first << ",nan,nan,nan,saturated\n";
            continue;
        }
        const double scale = NOMINAL_VREF / ADC_MAX / (NOMINAL_CURRENT * NOMINAL_GAIN);
        const double total_resistance = total.first * scale;
        const double compensated = (total.first - lead.first) * scale;
        try {
            std::cout << id << ',' << total.first << ',' << lead.first << ',' << compensated << ','
                      << temperature(compensated) << ',' << temperature(total_resistance) << ",ok\n";
        } catch (const std::exception&) {
            std::cout << id << ',' << total.first << ',' << lead.first << ',' << compensated << ",nan,nan,out_of_range\n";
        }
    }
    return 0;
}

