// ATmega328P, Uno pin names. Example 1 blink, 2 active-high button, 3 ADC threshold.
#define F_CPU 16000000UL
#include <avr/io.h>
#include <util/delay.h>
int main(void) {
    DDRB = _BV(PB5);
    UBRR0 = 103;
    UCSR0B = _BV(TXEN0);
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | 7;
    for (;;) {
#if EXAMPLE == 1
        PORTB ^= _BV(PB5);
#elif EXAMPLE == 2
        PORTB = PIND & _BV(PD2) ? _BV(PB5) : 0;
#elif EXAMPLE == 3
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        PORTB = ADC >= 512 ? _BV(PB5) : 0;
#else
#error Select EXAMPLE 1, 2 or 3
#endif
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = PORTB ? '1' : '0';
        _delay_ms(EXAMPLE == 1 ? 100 : 10);
    }
}
