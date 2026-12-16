#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>
#include <unordered_set>

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: precharge_guard SCENARIO\n";
        return 2;
    }
    const std::string scenario = argv[1];
    const std::unordered_set<std::string> valid{
        "normal", "open_resistor", "shorted_bus", "welded_main", "sensor_stuck"};
    if (!valid.count(scenario)) {
        std::cerr << "unknown scenario\n";
        return 2;
    }
    constexpr double pack_v=400.0, capacitance_f=0.002, precharge_ohm=50.0;
    constexpr double dt_s=0.001, command_s=0.010, timeout_s=0.500;
    constexpr double ready_ratio=0.90, max_current_a=7.0, ready_current_a=1.0;
    constexpr double off_bus_limit_v=20.0, duration_s=0.800;
    std::string state="OFF", fault="NONE";
    double actual_v=scenario=="welded_main" ? pack_v : 0.0;
    bool precharge_closed=false, main_closed=scenario=="welded_main";
    double precharge_start=-1.0, peak_current=0.0;
    int trip_ms=-1, main_close_ms=-1, overcurrent_samples=0;
    const int steps=static_cast<int>(std::lround(duration_s/dt_s))+1;
    for (int index=0; index<steps; ++index) {
        const double time_s=index*dt_s;
        const bool command=time_s>=command_s;
        const double measured_v=scenario=="sensor_stuck" ? 0.0 : actual_v;
        double current_a=0.0;
        if (precharge_closed) {
            if (scenario=="open_resistor") current_a=0.0;
            else current_a=scenario=="shorted_bus" ? pack_v/precharge_ohm
                                                    : (pack_v-actual_v)/precharge_ohm;
        }
        peak_current=std::max(peak_current,current_a);
        overcurrent_samples=current_a>max_current_a ? overcurrent_samples+1 : 0;
        if (state=="OFF") {
            if (measured_v>off_bus_limit_v) {
                state="FAULT"; fault="WELDED_CONTACTOR";
                trip_ms=static_cast<int>(std::lround(time_s*1000.0));
            } else if (command) {
                state="PRECHARGE"; precharge_closed=true; precharge_start=time_s;
            }
        } else if (state=="PRECHARGE") {
            const double elapsed=time_s-precharge_start;
            if (overcurrent_samples>=20) {
                state="FAULT"; fault="OVERCURRENT";
                trip_ms=static_cast<int>(std::lround(time_s*1000.0));
                precharge_closed=false;
            } else if (elapsed>=timeout_s) {
                state="FAULT"; fault="PRECHARGE_TIMEOUT";
                trip_ms=static_cast<int>(std::lround(time_s*1000.0));
                precharge_closed=false;
            } else if (measured_v>=ready_ratio*pack_v && current_a<=ready_current_a) {
                state="RUN"; main_closed=true; precharge_closed=false;
                main_close_ms=static_cast<int>(std::lround(time_s*1000.0));
            }
        }
        if (main_closed && scenario!="welded_main")
            actual_v=scenario=="shorted_bus" ? 0.0 : pack_v;
        else if (precharge_closed) {
            if (scenario=="open_resistor") {
            } else if (scenario=="shorted_bus") actual_v=0.0;
            else {
                const double decay=std::exp(-dt_s/(precharge_ohm*capacitance_f));
                actual_v=pack_v-(pack_v-actual_v)*decay;
            }
        }
    }
    std::cout<<scenario<<','<<state<<','<<fault<<','<<trip_ms<<','<<main_close_ms
             <<','<<std::fixed<<std::setprecision(9)<<peak_current<<','<<actual_v<<'\n';
}
