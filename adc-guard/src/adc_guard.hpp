#pragma once

#include <array>
#include <cstdint>
#include <stdexcept>

namespace adc_guard {

enum Flag : std::uint8_t {
  kNone = 0,
  kRail = 1,
  kStep = 2,
};

struct Config {
  std::uint16_t full_scale_code{4095};
  std::int32_t vref_mv{3300};
  std::int32_t offset_mv{0};
  std::int32_t gain_q15{32768};
  std::uint8_t average_window{8};
  std::uint16_t rail_low_code{4};
  std::uint16_t rail_high_code{4091};
  std::uint8_t rail_trip_count{3};
  std::int32_t max_step_mv{700};
};

struct Result {
  std::uint16_t code;
  std::int32_t calibrated_mv;
  std::int32_t filtered_mv;
  std::uint8_t flags;
};

class AdcGuard {
 public:
  explicit AdcGuard(Config config = {});
  Result step(std::uint16_t code);

 private:
  Config config_;
  std::array<std::int32_t, 16> samples_{};
  std::int64_t sum_{0};
  std::uint8_t count_{0};
  std::uint8_t index_{0};
  std::uint8_t rail_count_{0};
  std::int32_t previous_mv_{0};
  bool have_previous_{false};
};

}  // namespace adc_guard
