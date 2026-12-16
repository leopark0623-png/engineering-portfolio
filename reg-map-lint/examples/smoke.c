#include "../generated/registers.h"

_Static_assert(MOTOR_CTRL_CONTROL_ADDR == UINT32_C(0x40010000), "control address");
_Static_assert(MOTOR_CTRL_CONTROL_MODE_MASK == UINT32_C(0x00000006), "mode mask");
_Static_assert(MOTOR_CTRL_SETPOINT_TARGET_MASK == UINT32_C(0x00000FFF), "target mask");

int main(void) {
    return MOTOR_CTRL_IDENTITY_DEVICE_ID_POS == 0u ? 0 : 1;
}
