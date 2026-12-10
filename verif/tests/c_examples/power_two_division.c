/* Volatile divisors force RV32M DIV/REM instructions into the program. */
volatile unsigned int unsigned_divisor = 8;
volatile int signed_divisor = 8;

int main(void)
{
    unsigned int unsigned_value = 1023;
    int signed_value = -1023;
    unsigned int quotient_u = unsigned_value / unsigned_divisor;
    unsigned int remainder_u = unsigned_value % unsigned_divisor;
    int quotient_s = signed_value / signed_divisor;
    int remainder_s = signed_value % signed_divisor;

    if (quotient_u != 127 || remainder_u != 7) return 0;
    if (quotient_s != -127 || remainder_s != -7) return 0;
    return 1;
}
