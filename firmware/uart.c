// Freestanding UART0 position controller. MAX_CHANGE limits degrees per command.
// Power-on position is zero. No PWM pin or physical motor is driven.
#define UART0 ((volatile unsigned *)UART)
static inline __attribute__((always_inline)) void send(unsigned ch) {
    while ((UART0[7] >> 16) & 0x3ff) {}
    UART0[0] = ch;
}
// Direct ELF entry bypasses the SDK startup code. Initialize a DRAM stack first.
#define STR1(x) #x
#define STR(x) STR1(x)
__asm__(".text\n.literal .Lstack, " STR(STACK_TOP) "\n"
        ".global _start\n_start:\n l32r a1, .Lstack\n j controller\n");
void controller(void) {
    UART0[5] = 694;
    UART0[8] = 0x1c;
    unsigned position = 0;
    for (;;) {
        send('>');
        while (!(UART0[7] & 0x3ff)) {}
        unsigned n = UART0[0] & 255;
        if (n >= '0' && n <= '9') {
            unsigned target = (n - '0') * 20;
            if (target > position + MAX_CHANGE) position += MAX_CHANGE;
            else if (position > target + MAX_CHANGE) position -= MAX_CHANGE;
            else position = target;
            send(n);
            send(':');
            unsigned angle = position;
            send('0' + (angle >= 100));
            if (angle >= 100) angle -= 100;
            send('0' + angle / 10);
            send('0' + angle % 10);
        } else {
            send('?');
        }
        send(10);
    }
}
