/*
 * Practical 5: Generate Multiplication Table
 * A learning application displays multiplication tables for students.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int num, i;

    pj_header(5);
    printf("Enter a number: ");
    scanf("%d", &num);

    printf("Multiplication table of %d:\n", num);
    for (i = 1; i <= 10; i++) {
        printf("%d x %2d = %3d\n", num, i, num * i);
    }

    return 0;
}
