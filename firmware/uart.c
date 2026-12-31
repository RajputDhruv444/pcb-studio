// Freestanding Xtensa UART0 lesson. The host supplies only a single ASCII digit.
// Step 0..9 maps to a requested servo angle of 0..180 degrees.
#define UART0 ((volatile unsigned *)UART)
static inline __attribute__((always_inline)) void send(unsigned ch) {
    while ((UART0[7] >> 16) & 0x3ff) {}
    UART0[0] = ch;
}
void _start(void) {
    UART0[5] = 694;
    UART0[8] = 0x1c;
    send('>');
    while (!(UART0[7] & 0x3ff)) {}
    unsigned n = UART0[0] & 255;
    if (n >= '0' && n <= '9') {
        unsigned angle = (n - '0') * 20;
        send(n);
        send(':');
        send('0' + (angle >= 100));
        if (angle >= 100) angle -= 100;
        send('0' + angle / 10);
        send('0');
    } else {
        send('?');
    }
    send(10);
    for (;;) {}
}
