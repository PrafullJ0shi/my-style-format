/*
 * Practical 6: Calculate Factorial of a Number
 * Uses unsigned long long. Negative numbers are rejected.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int n, i;
    unsigned long long fact = 1;

    pj_header(6);
    printf("Enter a number: ");
    scanf("%d", &n);

    if (n < 0) {
        printf("Factorial is not defined for negative numbers.\n");
        return 0;
    }

    for (i = 1; i <= n; i++)
        fact = fact * i;

    printf("Factorial of %d is %llu.\n", n, fact);
    return 0;
}
