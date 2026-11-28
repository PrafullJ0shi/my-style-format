/*
 * Practical 7: Reverse a Number
 * Reverse a number entered by the user.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int num, n, remainder, reversed;

    pj_header(7);
    printf("Enter a number: ");
    scanf("%d", &num);

    n = num;
    if (n < 0) {
        n = -n;
    }

    reversed = 0;
    while (n > 0) {
        remainder = n % 10;
        reversed = reversed * 10 + remainder;
        n = n / 10;
    }

    if (num < 0) {
        reversed = -reversed;
    }

    printf("Reversed number is %d.\n", reversed);
    return 0;
}
