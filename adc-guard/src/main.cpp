#include "adc_guard.hpp"

#include <charconv>
#include <fstream>
#include <iostream>
#include <string>
#include <string_view>

namespace {

int parse_int(std::string_view text, const char* label) {
  int value = 0;
  const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
  if (result.ec != std::errc{} || result.ptr != text.data() + text.size()) {
    throw std::invalid_argument(std::string("invalid ") + label);
  }
  return value;
}

const char* flag_text(std::uint8_t flags) {
  if (flags == (adc_guard::kRail | adc_guard::kStep)) return "RAIL|STEP";
  if (flags == adc_guard::kRail) return "RAIL";
  if (flags == adc_guard::kStep) return "STEP";
  return "OK";
}

}  // namespace

int main(int argc, char** argv) {
  try {
    adc_guard::Config config;
    const char* input_path = nullptr;
    for (int i = 1; i < argc; ++i) {
      const std::string_view arg(argv[i]);
      auto next = [&](const char* label) -> int {
        if (++i >= argc) throw std::invalid_argument(std::string("missing ") + label);
        return parse_int(argv[i], label);
      };
      if (arg == "--offset-mv") config.offset_mv = next("offset");
      else if (arg == "--gain-q15") config.gain_q15 = next("gain");
      else if (arg == "--average") config.average_window = static_cast<std::uint8_t>(next("average"));
      else if (arg == "--max-step-mv") config.max_step_mv = next("step");
      else if (arg == "--rail-trip") config.rail_trip_count = static_cast<std::uint8_t>(next("rail trip"));
      else if (arg.starts_with("-")) throw std::invalid_argument("unknown option");
      else if (input_path) throw std::invalid_argument("only one input file is allowed");
      else input_path = argv[i];
    }
    if (!input_path) throw std::invalid_argument("input CSV path is required");
    std::ifstream input(input_path);
    if (!input) throw std::runtime_error("cannot open input CSV");

    adc_guard::AdcGuard guard(config);
    std::cout << "sample,code,calibrated_mv,filtered_mv,status\n";
    std::string line;
    std::size_t row = 0;
    bool first = true;
    while (std::getline(input, line)) {
      if (first && line == "code") {
        first = false;
        continue;
      }
      first = false;
      if (line.empty()) continue;
      const int parsed = parse_int(line, "ADC code");
      if (parsed < 0 || parsed > 65535) throw std::out_of_range("ADC code is outside uint16");
      const auto result = guard.step(static_cast<std::uint16_t>(parsed));
      std::cout << row++ << ',' << result.code << ',' << result.calibrated_mv
                << ',' << result.filtered_mv << ',' << flag_text(result.flags)
                << '\n';
    }
    if (row == 0) throw std::invalid_argument("input CSV has no samples");
    return 0;
  } catch (const std::exception& error) {
    std::cerr << "adc-guard: " << error.what() << '\n';
    return 2;
  }
}
