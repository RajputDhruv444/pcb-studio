// ATmega328P, Uno pin names. Example 1 blink, 2 active-high button, 3 ADC threshold, 4 servo.
#define F_CPU 16000000UL
#include <avr/io.h>
#include <util/delay.h>
int main(void) {
    DDRB = _BV(PB5);
    UBRR0 = 103;
    UCSR0B = _BV(TXEN0);
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | 7;
#if EXAMPLE == 4
    DDRB |= _BV(PB1);
    TCCR1B = _BV(CS11); // Timer 1 at 2 MHz
#endif
    for (;;) {
#if EXAMPLE == 1
        PORTB ^= _BV(PB5);
#elif EXAMPLE == 2
        PORTB = PIND & _BV(PD2) ? _BV(PB5) : 0;
#elif EXAMPLE == 3
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        PORTB = ADC >= 512 ? _BV(PB5) : 0;
#elif EXAMPLE == 4
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        uint16_t width = 2000 + (uint32_t)ADC * 2000 / 1023;
        TCNT1 = 0;
        PORTB |= _BV(PB1);
        while (TCNT1 < width) {}
        PORTB &= ~_BV(PB1);
        while (TCNT1 < 39700) {}
        continue;
#else
#error Select EXAMPLE 1 to 4
#endif
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = PORTB ? '1' : '0';
        _delay_ms(EXAMPLE == 1 ? 100 : 10);
    }
}
