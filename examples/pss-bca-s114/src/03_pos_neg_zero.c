/*
 * Practical 3: Check Whether a Number is Positive, Negative, or Zero
 * A temperature monitoring system records daily values.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    float t;

    pj_header(3);
    printf("Enter temperature: ");
    scanf("%f", &t);

    if (t > 0)
        printf("The temperature %.2f is positive.\n", t);
    else if (t < 0)
        printf("The temperature %.2f is negative.\n", t);
    else
        printf("The temperature is zero.\n");

    return 0;
}
