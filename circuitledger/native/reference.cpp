// CircuitLedger independent C++17 reference calculator.
// Browser calculations run in JavaScript; this command-line executable is verification only.
// Circuit equations are evaluated by conductance sums, independently of JS parallel-divider form.
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr double PI = 3.141592653589793238462643383279502884;
constexpr double MAX_SAFE_INTEGER = 9007199254740991.0;
struct Bound { double min; double max; bool integer = false; };
const std::array<Bound, 14> DESIGN_BOUNDS = {{
  {0,1000}, {.001,1000}, {.05,100}, {1,24,true}, {1,1e9}, {1,1e9},
  {0,50}, {.001,1e9}, {0,90}, {0,1e9}, {1,1e12}, {.001,1e9}, {1,1e9}, {0,99}
}};
const std::array<Bound, 11> ECON_BOUNDS = {{
  {1,1e6,true}, {0,1e6}, {0,100}, {0,100}, {0,1e6}, {0,100000},
  {0,100000}, {0,100000}, {0,1e12}, {0,1e12}, {0,100}
}};
const std::array<Bound, 4> BOM_BOUNDS = {{{.000001,1e6}, {0,1e9}, {0,1e9,true}, {0,3650,true}}};

double parse(const char* raw, const Bound bound) {
  std::string text(raw);
  std::size_t consumed = 0;
  double value;
  try { value = std::stod(text, &consumed); }
  catch (...) { throw std::invalid_argument("Expected a finite number."); }
  if (consumed != text.size() || !std::isfinite(value) || value < bound.min || value > bound.max || (bound.integer && value != std::floor(value))) {
    throw std::invalid_argument("Input is not finite or is outside its permitted range.");
  }
  return value;
}

double normalized_count(double value) {
  const auto nearest = std::round(value);
  const auto rounding_bound = 4 * std::numeric_limits<double>::epsilon() * std::max(1.0, std::abs(value));
  return std::abs(value - nearest) <= rounding_bound ? nearest : value;
}

struct Json {
  bool first = true;
  Json() { std::cout << std::setprecision(17) << '{'; }
  void key(const char* name) {
    if (!first) std::cout << ',';
    first = false;
    std::cout << '"' << name << "\":";
  }
  void number(const char* name, double value) {
    if (!std::isfinite(value)) throw std::runtime_error("Nonfinite computed output.");
    key(name); std::cout << value;
  }
  void nullable(const char* name, std::optional<double> value) {
    if (value) number(name, *value);
    else { key(name); std::cout << "null"; }
  }
  void close() { std::cout << "}\n"; }
};

struct Node {
  double gain;
  double thevenin;
  double driving_resistance;
};

Node node(const double top, const double bottom, const double source, const double load) {
  const double upper_g = 1 / (top + source);
  const double bottom_g = 1 / bottom;
  const double load_g = 1 / load;
  const double total_g = upper_g + bottom_g + load_g;
  return {upper_g / total_g, 1 / total_g, 1 / (upper_g + bottom_g)};
}

void circuit(const std::array<double,14>& d) {
  const auto base = node(d[4], d[5], d[9], d[10]);
  const double tolerance = d[6] / 100;
  const auto max_gain = node(d[4]*(1-tolerance), d[5]*(1+tolerance), d[9], d[10]);
  const auto min_gain = node(d[4]*(1+tolerance), d[5]*(1-tolerance), d[9], d[10]);
  const auto high_r = node(d[4]*(1+tolerance), d[5]*(1+tolerance), d[9], d[10]);
  const auto low_r = node(d[4]*(1-tolerance), d[5]*(1-tolerance), d[9], d[10]);
  const double tau = base.thevenin * d[7] * 1e-9;
  const double pole = 1 / (2 * PI * tau);
  const double out_nominal = base.gain * d[0];
  const double out_max = base.gain * d[1];
  const double worst_high = max_gain.gain * d[1];
  const double relative_signal = 1 / std::hypot(1.0, d[11] / pole);
  // KCL at the output avoids cancellation when Vout is extremely close to Vin.
  const double input_current = out_max * (1/d[5] + 1/d[10]);
  const double unloaded_gain = d[5] / (d[4] + d[5] + d[9]);
  Json output;
  output.number("gain", base.gain);
  output.number("voutNominal", out_nominal);
  output.number("voutMax", out_max);
  output.number("voutWorstLow", min_gain.gain * d[1]);
  output.number("voutWorstHigh", worst_high);
  output.number("headroomV", d[2] - worst_high);
  output.number("headroomPct", 100 * (1 - worst_high / d[2]));
  output.number("rThevenin", base.thevenin);
  output.number("rSource", base.driving_resistance);
  output.number("rSourceWorstHigh", high_r.driving_resistance);
  output.number("cutoffHz", pole);
  output.number("cutoffWorstLowHz", 1 / (2 * PI * high_r.thevenin * d[7] * 1e-9 * (1+d[8]/100)));
  output.number("cutoffWorstHighHz", 1 / (2 * PI * low_r.thevenin * d[7] * 1e-9 * (1-d[8]/100)));
  output.number("timeConstantMs", tau * 1000);
  output.number("relativeSignalGain", relative_signal);
  output.number("signalGain", base.gain * relative_signal);
  output.number("signalAttenuationDb", 20 * std::log10(relative_signal));
  output.number("adcLsbInputMv", 1000 * d[2] / std::pow(2.0,d[3]) / base.gain);
  output.number("powerTopMw", input_current * input_current * d[4] * 1000);
  output.number("powerBottomMw", out_max * out_max / d[5] * 1000);
  output.number("quiescentCurrentUa", input_current * 1e6);
  output.number("loadCurrentUa", out_max / d[10] * 1e6);
  output.number("loadingErrorPct", 100 * (1-base.gain/unloaded_gain));
  output.close();
}

void economics(const std::array<double,11>& e, const std::vector<std::array<double,4>>& bom) {
  double parts_each = 0, purchased_cash = 0, inventory_value = 0, rounding_value = 0;
  double total_required = 0, total_purchased = 0;
  for (const auto& part : bom) {
    parts_each += part[0] * part[1];
    const double used = normalized_count(e[0] * part[0]);
    const double required = std::ceil(used);
    const double bought = std::max(required, part[2]);
    purchased_cash += bought * part[1];
    inventory_value += (bought-used) * part[1];
    rounding_value += (required-used) * part[1];
    total_required += required;
    total_purchased += bought;
  }
  const double good = std::floor(normalized_count(e[0]*e[2]/100));
  const double labor_each = (e[5]+e[6])/60 * e[7];
  const double allowance_each = (parts_each+labor_each)*e[10]/100;
  const double production_each = parts_each+labor_each+allowance_each;
  const double production_total = production_each*e[0];
  const double fixed_total = e[8]+e[9];
  const double revenue = good*e[1];
  const double channel = revenue*e[3]/100;
  const double shipping = good*e[4];
  const double upfront = purchased_cash+e[0]*(labor_each+allowance_each)+fixed_total;
  const double variable_total = production_total+channel+shipping;
  if (std::max({production_total,purchased_cash,revenue,fixed_total,upfront,variable_total}) > 1e12) {
    throw std::invalid_argument("Economic scenario totals must not exceed CAD 1 trillion; this model limit preserves numeric precision.");
  }
  std::optional<double> unit_cost, contribution, margin, break_even;
  if (good > 0) {
    unit_cost = production_total/good;
    contribution = e[1]*(1-e[3]/100)-e[4]-*unit_cost;
    if (e[1]>0) margin = *contribution/e[1]*100;
    if (*contribution>0) {
      const double count = std::ceil(normalized_count(fixed_total / *contribution));
      if (count <= MAX_SAFE_INTEGER) break_even = count;
    }
  }
  Json output;
  output.number("goodUnits", good);
  output.number("bomPerAttempt", parts_each);
  output.number("laborPerAttempt", labor_each);
  output.number("contingencyPerAttempt", allowance_each);
  output.number("productionPerAttempt", production_each);
  output.number("productionCost", production_total);
  output.nullable("unitCost", unit_cost);
  output.nullable("contributionPerUnit", contribution);
  output.nullable("contributionMarginPct", margin);
  output.number("revenue", revenue);
  output.number("channelFees", channel);
  output.number("shipping", shipping);
  output.number("variableCost", variable_total);
  output.number("fixedCost", fixed_total);
  output.number("batchProfit", revenue-channel-shipping-production_total-fixed_total);
  output.nullable("breakEvenUnits", break_even);
  output.number("procurementCash", purchased_cash);
  output.number("excessInventoryValue", inventory_value);
  output.number("roundingReserveValue", rounding_value);
  output.number("upfrontCash", upfront);
  output.number("totalRequired", total_required);
  output.number("totalPurchased", total_purchased);
  for (int pct : {25,50,75,100}) {
    const auto sold = std::floor(normalized_count(good*pct/100));
    const auto sales = sold*e[1];
    const auto result = sales-sales*e[3]/100-sold*e[4]-production_total-fixed_total;
    output.number(("sold"+std::to_string(pct)).c_str(), sold);
    output.number(("salesStress"+std::to_string(pct)).c_str(), result);
  }
  output.close();
}

void help() {
  std::cout << "CircuitLedger C++17 independent numeric reference (not the browser runtime)\n"
    << "circuitledger-reference circuit vinNominal vinMax adcVref adcBits rTop rBottom resistorTolerancePct capNf capTolerancePct sourceResistance loadResistance signalHz maxSourceImpedance headroomPct\n"
    << "circuitledger-reference economics batchSize sellingPrice yieldPct channelFeePct shippingPerUnit assemblyMinutes testMinutes laborRate nre tooling contingencyPct [quantity unitCost moq leadDays]...\n"
    << "Outputs JSON. Prices are illustrative CAD inputs; no quotes, hardware tests, or demand forecasts.\n";
}
}  // namespace

int main(int argc, char** argv) {
  try {
    if (argc == 1 || (argc == 2 && std::string(argv[1]) == "--help")) { help(); return 0; }
    const std::string mode(argv[1]);
    if (mode == "circuit") {
      if (argc != 16) throw std::invalid_argument("Circuit mode requires exactly 14 numeric inputs.");
      std::array<double,14> design{};
      for (std::size_t i=0; i<design.size(); ++i) design[i] = parse(argv[i+2],DESIGN_BOUNDS[i]);
      if (design[1] < design[0]) throw std::invalid_argument("Maximum input voltage must not be lower than nominal voltage.");
      circuit(design);
    } else if (mode == "economics") {
      if (argc < 13 || (argc-13)%4 != 0 || (argc-13)/4 > 200) throw std::invalid_argument("Economics mode requires 11 numeric inputs, followed by up to 200 groups of four BOM inputs.");
      std::array<double,11> econ{};
      for (std::size_t i=0; i<econ.size(); ++i) econ[i] = parse(argv[i+2],ECON_BOUNDS[i]);
      std::vector<std::array<double,4>> bom;
      for (int i=13; i<argc; i+=4) {
        std::array<double,4> part{};
        for (std::size_t field=0; field<4; ++field) part[field] = parse(argv[i+field],BOM_BOUNDS[field]);
        bom.push_back(part);
      }
      economics(econ,bom);
    } else throw std::invalid_argument("Unknown mode; use --help.");
    return 0;
  } catch (const std::exception& error) {
    std::cerr << "Input/calculation error: " << error.what() << '\n';
    return 2;
  }
}
