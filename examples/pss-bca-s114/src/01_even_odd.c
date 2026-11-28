/*
 * Practical 1: Check Even or Odd Number
 * A utility company wants to classify customer IDs as even or odd.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int id;

    pj_header(1);
    printf("Enter customer ID: ");
    scanf("%d", &id);

    if (id % 2 == 0)
        printf("Customer ID %d is even.\n", id);
    else
        printf("Customer ID %d is odd.\n", id);

    return 0;
}
