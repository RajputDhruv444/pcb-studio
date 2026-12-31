// ATmega328P, Uno pin names. Example 1 blink, 2 active-high button, 3 ADC threshold, 4 servo, 5 ultrasonic alarm, 6 motor bridge.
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
#if EXAMPLE == 5
    DDRD = _BV(PD3); // TRIG D3, ECHO D4
    TCCR1B = _BV(CS11);
#elif EXAMPLE == 6
    DDRD = _BV(PD5) | _BV(PD6) | _BV(PD7); // enable, IN1, IN2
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
#elif EXAMPLE == 5
        PORTD = _BV(PD3);
        _delay_us(12);
        PORTD = 0;
        TCNT1 = 0;
        while (!(PIND & _BV(PD4)) && TCNT1 < 6000) {}
        uint8_t detected = PIND & _BV(PD4);
        TCNT1 = 0;
        while ((PIND & _BV(PD4)) && TCNT1 < 50000) {}
        uint16_t ticks = TCNT1;
        uint8_t valid = detected && ticks < 50000;
        PORTB = valid && ticks < 30 * 116 ? _BV(PB5) : 0;
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = !valid ? '?' : PORTB ? 'A' : '.';
        _delay_ms(65);
        continue;
#elif EXAMPLE == 6
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        uint16_t width = ADC;
        PORTD = 0;
        _delay_us(50);
        if (width) {
            uint8_t dir = PIND & _BV(PD2) ? _BV(PD7) : _BV(PD6);
            PORTD = dir | _BV(PD5);
            for (uint16_t i = 0; i < width; i++) _delay_us(1);
            PORTD = dir;
        }
        for (uint16_t i = width; i < 1024; i++) _delay_us(1);
        continue;
#else
#error Select EXAMPLE 1 to 6
#endif
        while (!(UCSR0A & _BV(UDRE0))) {}
        UDR0 = PORTB ? '1' : '0';
        _delay_ms(EXAMPLE == 1 ? 100 : 10);
    }
}
