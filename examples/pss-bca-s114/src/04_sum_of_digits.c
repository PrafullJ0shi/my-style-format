/*
 * Practical 4: Calculate Sum of Digits
 * A banking system needs to verify numeric codes by summing their digits.
 * Negative codes are handled by taking the absolute value.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int code, n, digit, sum;

    pj_header(4);
    printf("Enter bank code: ");
    scanf("%d", &code);

    n = code;
    if (n < 0) {
        n = -n;     /* use absolute value */
    }

    sum = 0;
    while (n > 0) {
        digit = n % 10;
        sum = sum + digit;
        n = n / 10;
    }

    printf("Sum of digits of %d is %d.\n", code, sum);
    return 0;
}
