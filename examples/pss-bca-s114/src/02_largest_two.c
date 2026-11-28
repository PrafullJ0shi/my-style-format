/*
 * Practical 2: Find the Largest of Two Numbers
 * A school needs to identify the higher score between two students.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int a, b;

    pj_header(2);
    printf("Enter score of student 1: ");
    scanf("%d", &a);
    printf("Enter score of student 2: ");
    scanf("%d", &b);

    if (a > b)
        printf("The higher score is %d.\n", a);
    else if (b > a)
        printf("The higher score is %d.\n", b);
    else
        printf("Both students have the same score: %d.\n", a);

    return 0;
}
