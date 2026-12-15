#include "adc_guard.hpp"

#include <algorithm>
#include <cstdlib>
#include <limits>

namespace adc_guard {
namespace {

bool valid_window(std::uint8_t value) {
  return value == 1 || value == 2 || value == 4 || value == 8 || value == 16;
}

std::int64_t round_shift_q15(std::int64_t value) {
  if (value >= 0) {
    return (value + (1 << 14)) >> 15;
  }
  return -(((-value) + (1 << 14)) >> 15);
}

}  // namespace

AdcGuard::AdcGuard(Config config) : config_(config) {
  if (config_.full_scale_code == 0 || config_.vref_mv <= 0 ||
      config_.gain_q15 <= 0 || !valid_window(config_.average_window) ||
      config_.rail_low_code >= config_.rail_high_code ||
      config_.rail_high_code > config_.full_scale_code ||
      config_.rail_trip_count == 0 || config_.max_step_mv < 0) {
    throw std::invalid_argument("invalid ADC configuration");
  }
  const std::int64_t largest =
      static_cast<std::int64_t>(config_.vref_mv - config_.offset_mv) *
      config_.gain_q15;
  if (std::abs(largest) > std::numeric_limits<std::int32_t>::max() * (1LL << 15)) {
    throw std::invalid_argument("calibration range can overflow");
  }
}

Result AdcGuard::step(std::uint16_t code) {
  if (code > config_.full_scale_code) {
    throw std::out_of_range("ADC code exceeds full scale");
  }
  const auto nominal = static_cast<std::int32_t>(
      (static_cast<std::int64_t>(code) * config_.vref_mv +
       config_.full_scale_code / 2) /
      config_.full_scale_code);
  const auto corrected = round_shift_q15(
      static_cast<std::int64_t>(nominal - config_.offset_mv) *
      config_.gain_q15);
  const auto calibrated = static_cast<std::int32_t>(
      std::clamp<std::int64_t>(corrected, 0, config_.vref_mv));

  if (count_ < config_.average_window) {
    samples_[index_] = calibrated;
    sum_ += calibrated;
    ++count_;
  } else {
    sum_ -= samples_[index_];
    samples_[index_] = calibrated;
    sum_ += calibrated;
  }
  index_ = static_cast<std::uint8_t>((index_ + 1) % config_.average_window);
  const auto filtered = static_cast<std::int32_t>((sum_ + count_ / 2) / count_);

  std::uint8_t flags = kNone;
  if (code <= config_.rail_low_code || code >= config_.rail_high_code) {
    if (rail_count_ < 255) {
      ++rail_count_;
    }
  } else {
    rail_count_ = 0;
  }
  if (rail_count_ >= config_.rail_trip_count) {
    flags |= kRail;
  }
  if (have_previous_ &&
      std::abs(static_cast<std::int64_t>(calibrated) - previous_mv_) >
          config_.max_step_mv) {
    flags |= kStep;
  }
  previous_mv_ = calibrated;
  have_previous_ = true;
  return {code, calibrated, filtered, flags};
}

}  // namespace adc_guard
